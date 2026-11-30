# Deploying Crypt Keeper

This puts the app on a public URL, for example for the Kiroween submission. Read "Safety model"
first: this app can run code, and the settings below decide whose.

## Safety model

Proof of life runs a package's own code. The container is not a security boundary against that
code, so the public image only runs packages from a **curated list**:

- `CRYPT_KEEPER_PROOF_ALLOWLIST` (set in the `Dockerfile` to `attrdict,hyper,unittest2,flask-restplus`)
  names the only packages the server will execute.
- Any other package still gets the live exhume, autopsy, revival and diffs. None of that executes
  anything. The verdict reads `unverified` and says why.
- `/proof-of-life`, which runs source the caller posts, returns 403 while any list is in force.

**Every ambiguous setting fails closed.** The image sets `CRYPT_KEEPER_PUBLIC=1`. With it, a *missing*
allow-list means no package runs, and a blank one means none in any mode. So deleting the variable by
mistake, or a quoting slip that leaves it empty, switches execution off instead of on. Running every
package takes an explicit `CRYPT_KEEPER_PROOF_ALLOWLIST=*`, which this image never sets. Do not set it
on a public service. Any unrecognised value of `CRYPT_KEEPER_PUBLIC` also counts as public.

Do not add a package to the list unless you have looked at it, and its dependencies. The code that runs
is the latest PyPI release of each listed package and of everything it depends on.

**Dependencies need a review too.** On a public host, a listed package only runs if every direct
dependency it declares is named in `backend/proof/approved_dependencies.json` for that package. A
package with no entry in the file does not run. To add a package:

```powershell
python scripts/review_dependencies.py somepackage            # prints its direct dependencies and the full set pip would install
# read them, then record what you read:
python scripts/review_dependencies.py somepackage --write
```

The review covers what the package declares **and what a revival adds** (for example `setuptools<81` when the code imports
`pkg_resources`; `flask-restplus` needed this), because the server runs the revived package too and refuses a dependency
nobody reviewed. Then add the name to `CRYPT_KEEPER_PROOF_ALLOWLIST` and rebuild the image. A test fails if a package
on the `Dockerfile` list has no entry. This covers **direct** dependencies only: pip still picks the
latest release of their dependencies at run time, so a malicious new release of one of those would be
installed. A review of the four listed packages found 15 projects in the full graph, all on PyPI today.
Hash-pinned lock files would close that and are not done.

Other things to know:

- **Use a service account with no permissions** (the steps below). Code in the container can ask the
  cloud metadata server for the runtime service account's token. By default Cloud Run uses the Compute
  Engine default account, which in many projects holds broad roles. With a dedicated account that has
  no roles, a stolen token can do almost nothing.
- **No secrets in the service environment.** On Linux a child process running as the same user can
  read its parent's environment through `/proc`. The sandbox scrubs the child's own environment,
  not that. Do not set tokens on this service.
- The container has outbound internet access (the sandbox needs it for `pip`).
- Turn execution off completely with `CRYPT_KEEPER_PROOF_OF_LIFE=off`.
- **Hostile uploads are bounded.** Request bodies are limited by the bytes actually received (a chunked
  request has no `Content-Length`), and an archive is refused before it is unpacked if it has more than
  20,000 entries or claims more than 250 MB, on top of the 20 MB download cap.
- **The sandboxed child is limited.** Output over 10 MB, a run directory over 1 GB and a total run time
  over 600 s stop the run. On Linux the child also has limits on core dumps, file size (256 MB),
  process count and address space (3 GB of virtual memory, not resident memory;
  `CRYPT_KEEPER_CHILD_MEM_MB`, `0` turns it off). A large package may need the limit raised. Processes
  a package leaves behind are killed after each step.
- **Each client is rate limited.** On a public host, a client may make 30 costly requests (`/revive`, `/revive/stream`,
  `/revive/export`, `/proof-of-life`, `/exhume`, `/autopsy`, `/resurrect`) per 10 minutes; more get a 429 with
  `Retry-After`. Reads (the page, `/health`, the status) are never limited. The client is the address the host's own proxy
  appended to `X-Forwarded-For` (`CRYPT_KEEPER_TRUSTED_PROXY_HOPS` from the right, default 1), because anything to its left
  was sent by the client and can be anything. A missing or malformed `CRYPT_KEEPER_RATE_LIMIT` means the default limit;
  only `off` turns it off. **Check after deploying** that it keys on the real address: see "Check the rate limit" below.
- **A whole request has a time budget.** Downloading the source and looking up its dependencies have 120 s together
  (a source that trickles in is stopped with a 504); running the package has its 600 s; the retry with the original
  dependencies only starts if a whole run still fits in 900 s, the host's request timeout.
- **Not done:** running the sandboxed child as a different user from the app. Cost and load are also bounded by
  `--max-instances`, the slot limit `CRYPT_KEEPER_MAX_PROOFS` and the exhume limit `CRYPT_KEEPER_MAX_EXHUMES`.

## What was and was not tested

Tested here, on the real image (rebuilt from this `Dockerfile` after the safety fixes, Python 3.12 inside):

- the image builds and starts, and the UI loads from it
- `scripts/smoke_test.py` passes all its checks against it: health, Python 3.12 present, a full
  streamed `attrdict` run (`resurrected`, 8 to 16 s in my runs), progress events arriving one by one, an
  unlisted package (`docopt`) getting an autopsy but **no execution**, and a posted-source request
  refused with 403
- **the deploy mistake the fail-closed rule is for:** a container started with a *blank*
  `CRYPT_KEEPER_PROOF_ALLOWLIST`. Nothing executed, the verdict said why, and posted source got 403.
  The same result with the variable removed entirely, on a local server with `CRYPT_KEEPER_PUBLIC=1`
- a real `uvicorn` server over a socket: a chunked body over the 25 MB limit gets 413 (and a 1 MB one
  gets through to normal validation), a declared 100 MB body gets 413, and malformed or conflicting
  `Content-Length` headers get 400. The server survived all of it
- the archive caps against real packages. The largest source archive I tried (`django`) has 10,312
  entries and 47 MB unpacked, `sqlalchemy` has 69 MB unpacked; the caps are 20,000 entries and 250 MB
- the proxy and host rules, using the headers a platform sends: https origin with
  `X-Forwarded-Proto: https` is accepted; a missing header, an http page against an https site, a
  foreign origin and an unknown Host are refused; a `*.run.app` host is accepted
- the UI against the container, including the curated-list notice and the skipped stages

**Not tested** (no `gcloud` or `flyctl` here, and no cloud account):

- the deploy commands below, including the service-account steps, which are written from the Cloud
  Run documentation
- how Cloud Run's own front end treats very large or chunked requests (our limit is 25 MB)
- streaming through Cloud Run's front end. It is reported to work for chunked responses without
  special settings, but I have not seen it. If it buffers, the UI still works, but the progress
  list jumps to done at the end.
- cold-start time and memory sizing under real traffic

Run `scripts/smoke_test.py` against the deployed URL first. It tells you which of these held.

## Cloud Run

You need a Google account, a project with billing enabled, and the
[gcloud CLI](https://cloud.google.com/sdk/docs/install). New customers get free credit, and Cloud Run
scales to zero when idle.

**1. Create a runtime service account with no roles.** Do not skip this: it is what limits the damage
if code in the container asks the metadata server for credentials.

```powershell
gcloud auth login
gcloud config set project YOUR_PROJECT_ID

gcloud iam service-accounts create crypt-keeper-run `
  --display-name "Crypt Keeper runtime (no roles)"
```

Do not grant this account any role. If a later step fails with `iam.serviceaccounts.actAs`, grant
*yourself* the Service Account User role on this one service account. That is a permission for you to
attach it, not a permission for the account.

**2. Deploy with it.**

```powershell
# from the repository root (where the Dockerfile is)
gcloud run deploy crypt-keeper `
  --source . `
  --region us-central1 `
  --service-account crypt-keeper-run@YOUR_PROJECT_ID.iam.gserviceaccount.com `
  --allow-unauthenticated `
  --cpu 2 --memory 2Gi `
  --timeout 900 `
  --concurrency 4 `
  --max-instances 3
```

The first run asks to enable the Cloud Build, Artifact Registry and Cloud Run APIs and to create a
repository. Answer yes. It builds the image remotely, so you do not need Docker. When it finishes it
prints the **Service URL**.

**3. Check the account and the roles.** Both commands should show what is written here:

```powershell
# prints crypt-keeper-run@YOUR_PROJECT_ID.iam.gserviceaccount.com
gcloud run services describe crypt-keeper --region us-central1 `
  --format "value(spec.template.spec.serviceAccountName)"

# prints nothing: the account holds no roles on the project
gcloud projects get-iam-policy YOUR_PROJECT_ID --flatten "bindings[].members" `
  --filter "bindings.members:crypt-keeper-run@" --format "table(bindings.role)"
```

**4. Check the app:**

```powershell
python scripts/smoke_test.py https://YOUR-SERVICE-URL
```

What the flags do:

| Flag | Why |
|---|---|
| `--cpu 2 --memory 2Gi` | Each proof of life builds a virtualenv and installs packages; a run uses two at once. |
| `--timeout 900` | A run takes 10 to 60 seconds for the listed packages; the default of 5 minutes is enough, this leaves room. |
| `--concurrency 4` | Requests handled by one instance at once. Lower it if runs fail from memory pressure. |
| `--max-instances 3` | Caps cost and load if the URL is shared widely. |
| `--allow-unauthenticated` | Judges must be able to open the URL without logging in. |

For the judging period you can add `--min-instances 1` to avoid the first-request cold start. It
bills continuously, so check the price and remove it afterwards.

### Settings (environment variables)

| Variable | Default in the image | Meaning |
|---|---|---|
| `CRYPT_KEEPER_PUBLIC` | `1` | Public-host mode: a missing allow-list means *no* package runs. Leave it on. |
| `CRYPT_KEEPER_PROOF_ALLOWLIST` | `attrdict,hyper,unittest2,flask-restplus` | Packages that may be executed. Blank means none. `*` alone means every package (never on a public host). |
| `CRYPT_KEEPER_PROOF_OF_LIFE` | on | `off` disables execution entirely. |
| `CRYPT_KEEPER_ALLOWED_HOSTS` | `*.run.app,*.fly.dev,localhost,127.0.0.1` | Host headers accepted. Add a custom domain here. |
| `CRYPT_KEEPER_ALLOWED_ORIGINS` | local dev origins | Extra browser origins allowed to POST. The site's own origin is always allowed. |
| `CRYPT_KEEPER_MAX_PROOFS` | `4` | Concurrent sandbox runs. A `/revive` uses two. |
| `CRYPT_KEEPER_MAX_EXHUMES` | `8` | Concurrent downloads and unpackings. Each holds an archive in memory. |
| `CRYPT_KEEPER_CHILD_MEM_MB` | `3072` | Address-space limit for each sandboxed process (Linux). `0` disables it. |
| `CRYPT_KEEPER_RATE_LIMIT` | `30/600` on a public host, none locally | Costly requests per client per window, as `requests/seconds`. Missing or malformed on a public host means the default; only `off` disables it. |
| `CRYPT_KEEPER_TRUSTED_PROXY_HOPS` | `1` | How many proxies append to `X-Forwarded-For` in front of the app. The client is that many entries from the right. |
| `CRYPT_KEEPER_ALLOW_SOURCE_BUILDS` | off | Local use only: build a dependency with no wheel from source (runs its `setup.py`). Ignored while `CRYPT_KEEPER_PUBLIC` is on, so it cannot be switched on for a public host by mistake. |

To change one after deploying (the allowlist contains commas, so use gcloud's alternate delimiter;
see `gcloud topic escaping`):

```powershell
gcloud run services update crypt-keeper --region us-central1 `
  --update-env-vars "^@^CRYPT_KEEPER_PROOF_ALLOWLIST=attrdict,hyper,unittest2"
gcloud run services update crypt-keeper --region us-central1 --update-env-vars CRYPT_KEEPER_PROOF_OF_LIFE=off
```

### If something goes wrong

| Symptom | Likely cause and fix |
|---|---|
| "origin not allowed" when you press Raise it | The platform did not send `X-Forwarded-Proto`. Set `CRYPT_KEEPER_ALLOWED_ORIGINS` to `https://YOUR-SERVICE-URL`. |
| `400 Invalid host header` | Add the host to `CRYPT_KEEPER_ALLOWED_HOSTS` (for a custom domain). |
| Stages do not tick; everything appears at the end | The response is being buffered. The result is still correct. |
| A run fails or the instance restarts | Out of memory. Raise `--memory` or lower `--concurrency`. |
| `503 The crypt is busy` | All sandbox or exhume slots are in use. Wait, or raise `CRYPT_KEEPER_MAX_PROOFS` and memory together. |
| `429 The crypt needs rest` | One client made more than the limit of costly requests. Wait for `Retry-After`, or raise `CRYPT_KEEPER_RATE_LIMIT`. |
| `504 The crypt is too slow to open` | PyPI or GitHub took more than 120 s to send the package. Usually temporary; try again. |
| A listed package shows "dependencies have not been reviewed" | Its dependencies changed, or it has no entry in `approved_dependencies.json`. Run `scripts/review_dependencies.py PACKAGE`, read the output, then `--write` and rebuild. |
| Every verdict reads "Proof of life is not enabled for any package" | The allow-list is missing or blank, and the service is failing closed on purpose. Set `CRYPT_KEEPER_PROOF_ALLOWLIST` again (see the command above). |
| `413 ... too large to exhume` | The package's source archive is over a limit (20 MB download, 20,000 entries or 250 MB unpacked). It is refused whole, not partly analysed. |
| GitHub repositories fail with "rate limit" | Unauthenticated GitHub allows few requests per hour. The curated demo needs only PyPI. |

## Azure Container Apps (tested)

**Live:** https://crypt-keeper.calmwater-33e05cb8.eastus2.azurecontainerapps.io/ (deployed from commit `95abb3d`).

Checked on the live site with `scripts/smoke_test.py` for all four listed packages: the three revivals pass every check,
`flask-restplus` is the intended still-dead case, progress streams as separate events through Azure's proxy, an unlisted
package is not executed and posted source is refused. The rate limit was checked behind Azure's proxy (below). Not tested:
runs longer than the ingress timeout (240 s by default), which the listed packages never reach (10 to 25 s).

**No Azure registry.** The image is public on GitHub Container Registry, so Azure pulls it without credentials and there is
no registry to pay for. (An Azure Container Registry costs a fixed amount per day whether or not anyone visits; it cannot be
deleted after deploying, because every new replica, including each cold start from zero, pulls the image again.)

```powershell
# 1. Build and push the image (gh's token needs the write:packages scope)
$sha = git rev-parse --short HEAD
docker build --label "org.opencontainers.image.source=https://github.com/ManishAgarwal29/crypt-keeper" -t ghcr.io/manishagarwal29/crypt-keeper:$sha .
gh auth token | docker login ghcr.io -u ManishAgarwal29 --password-stdin
docker push ghcr.io/manishagarwal29/crypt-keeper:$sha
docker logout ghcr.io
# 2. Once, on GitHub: Packages > crypt-keeper > Package settings > Change visibility > Public.
#    Check: `docker pull` works with no login.

# 3. Create the app
az group create -n crypt-keeper-rg -l eastus2
az containerapp env create -n crypt-keeper-env -g crypt-keeper-rg -l eastus2
az containerapp create -n crypt-keeper -g crypt-keeper-rg --environment crypt-keeper-env `
  --image ghcr.io/manishagarwal29/crypt-keeper:$sha `
  --ingress external --target-port 8080 --cpu 1 --memory 2Gi --min-replicas 0 --max-replicas 2 `
  --env-vars "CRYPT_KEEPER_ALLOWED_HOSTS=*.azurecontainerapps.io,localhost,127.0.0.1"
python scripts/smoke_test.py https://<fqdn printed by the last command>

# To ship a new version: steps 1, then
az containerapp update -n crypt-keeper -g crypt-keeper-rg --image ghcr.io/manishagarwal29/crypt-keeper:$sha
```

Resources and charges (list prices, checked when this was deployed): the resource group and the Consumption environment are
free; the app is billed per second only while a replica runs, inside a monthly free grant of 180,000 vCPU-seconds and 360,000
GiB-seconds (about 50 hours of this 1 vCPU / 2 GiB app); the log workspace that `env create` adds is free up to 5 GB a month.
Expected cost for a demo: nothing. Both free allowances are shared with anything else in the subscription. Put a budget alert
on the subscription, and remove everything after judging with `az group delete -n crypt-keeper-rg`.

Notes:
- The app has **no managed identity** (`identity: None`) and no registry credentials, so code in the container has no cloud
  token or secret to ask for. Do not add either.
- `CRYPT_KEEPER_ALLOWED_HOSTS` must include `*.azurecontainerapps.io`, or every request is a 400.
- `--min-replicas 0` costs nothing when idle; the first request after a pause takes a few seconds longer.
- The rate limit is counted per replica. With `--max-replicas 2`, a client whose requests land on both replicas can make up
  to twice the limit; at demo traffic there is one replica.
- `az containerapp up --source .` (build in Azure) crashed on Windows with `'charmap' codec can't encode characters` while
  streaming the build log, which is one more reason to build locally and push.

### Check the rate limit

The limit has to key on the client's real address, which depends on how the host's proxy fills `X-Forwarded-For`. Send
requests with a different made-up address on the left each time. If the limit keys on the real address, they are refused
once the client's 30 are used up; if it trusted the made-up part, none would be.

**Checked on Azure:** after the smoke test (12 requests), the 19th such request was the first refused (12 + 18 = 30), so
Azure's proxy appends exactly one entry and the default `CRYPT_KEEPER_TRUSTED_PROXY_HOPS=1` is right.

```powershell
$u = "https://<your-app>"
1..31 | % { try { (Invoke-WebRequest "$u/autopsy" -Method Post -ContentType application/json -Headers @{ Origin = $u; "X-Forwarded-For" = "10.0.0.$_" } -Body '{"ref":{"source":"pypi","identifier":"x"}}' -UseBasicParsing).StatusCode } catch { $_.Exception.Response.StatusCode.value__ } }
```

If the 31st is not 429, the proxy adds more than one entry: set `CRYPT_KEEPER_TRUSTED_PROXY_HOPS` accordingly.

## Fly.io (alternative, not tested)

Fly builds the same `Dockerfile`. Roughly: install `flyctl`, run `fly launch --no-deploy` in the
repository root, set the internal port to `8080` and a 2 GB memory size in the generated
`fly.toml`, enable auto-stop for machines, then `fly deploy`. Then run `scripts/smoke_test.py`
against the `*.fly.dev` URL. The image already allows `*.fly.dev` hosts.

## Run the image locally

```powershell
docker build -t crypt-keeper .
docker run --rm -p 8080:8080 crypt-keeper
python scripts/smoke_test.py http://127.0.0.1:8080
```

## Not done

- A recorded-run fallback (replaying saved results if the live host is down).
- Running the sandboxed child as a separate user.
- Hash-pinned dependencies for the listed packages (their transitive dependencies are not reviewed).
- Running arbitrary packages safely for the public. That needs real isolation per run, such as
  [Cloud Run sandboxes](https://docs.cloud.google.com/run/docs/code-execution) (Preview) or a remote
  sandbox service, and is a larger change than this demo needs.
