# The Undertaker

A nightly check on a watchlist of abandoned Python packages. It answers one question: **did anything change
that makes a dead package worth reviving?**

```powershell
python undertaker/undertake.py          # from the repository root; needs the backend requirements installed
```

For each package in `watchlist.txt` it fetches the latest release from PyPI, runs the Coroner (what is
broken on Python 3.12) and the Necromancer (what can be rewritten), triages the result, and compares it with
the previous night (`state.json`). It writes `REPORT.md` and lists what needs attention:

| Change | Meaning |
|---|---|
| `newly_revivable` | Every removed API in it can now be rewritten. A rule was added, or a dependency moved. |
| `new_release` | The package published a new release. Someone may have revived it upstream. |
| `no_longer_revivable` | It was revivable and is not anymore. |
| `unreadable` / `readable_again` | PyPI could not be reached for it, and the last known status is kept meanwhile. |

It is **static and deterministic**: it executes no package code and uses no LLM, so the same night gives the same report.

## How good is the prediction?

Not very, and the report says so. The status is a prediction from the rewrites alone. Checked against the real
proof-of-life runs on Python 3.12 (see `docs/BENCHMARK.md` for the full set):

- `flask-restplus` is triaged `revivable` but is **still dead**: it needs a function removed from `werkzeug`,
  which no rewrite can fix.
- `hyper` is triaged `needs_human` but **comes back to life** with 95 of its tests passing: the leftover items
  do not stop it importing.
- `pep8` is triaged `needs_human` and is in fact alive on 3.12.

So treat `revivable` and `new_release` as "worth checking", and confirm with proof of life:

```powershell
python scripts/smoke_test.py http://127.0.0.1:8000 --package NAME     # against a local server
```

## Running it nightly with Kiro Crew

**Running, as job `d5a5eb68`:** a Kiro Crew script cron, every night at 3:00 AM IST. Registered with Kiro Crew 0.13.1 on
December 1, 2026, then triggered once from the CLI: Crew ran it in 25.7 s with status `success` (its own run record is in
`crew-run-history.jsonl`). That run flagged `Flask-Cache` as newly revivable, and the benchmark had independently found
that Flask-Cache does come back to life on Python 3.12.

It is a **script** cron, not an agent job: Crew runs a Python function with no model, so a night costs no credits and gives
the same report for the same PyPI. Crew provides the schedule, the run history, failure alerts and the dashboard.

How it is wired (each point is something Crew enforces):
- **Crew only runs scripts from `~/.kiro/crew/crons/`**, and scans them when the job is added. `crew_cron.py` here is the
  shim; it is copied there as `undertaker.py`.
- **Crew runs the script with its own bundled Python,** which does not have the backend's dependencies (httpx, pydantic).
  So the shim uses only the standard library and runs `undertake.py` with a Python that has them
  (`CRYPT_KEEPER_PYTHON`, default the one this was built with). A failed night raises, so Crew records it as an Error.
- **Crew passes the function a context argument;** `run(*args, **kwargs)` accepts it.

```powershell
copy undertaker\crew_cron.py $env:USERPROFILE\.kiro\crew\crons\undertaker.py
kirocrew cron add "undertaker" "Re-triage the Crypt Keeper watchlist of abandoned packages" --cron "0 3 * * *" `
  --timezone "Asia/Kolkata" --script $env:USERPROFILE\.kiro\crew\crons\undertaker.py:run --timeout-secs 1800 `
  --no-persistent-session --minimal-context
kirocrew cron trigger <job id>        # run once now; the gateway must be running (`kirocrew gateway`)
kirocrew cron list
```

Things to know:
- Jobs fire only while the Crew gateway is running. A night missed while it was down is not replayed.
- Each run's result goes to the dashboard notifications (and Slack, if configured). The report itself is
  `undertaker/REPORT.md`, and `state.json` is what the next night compares against.

## Files

| File | What it is |
|---|---|
| `undertake.py` | The script. Orchestration only: the logic is in `backend/necromancer/triage.py` (pure, tested). |
| `watchlist.txt` | The packages to watch. Add a line to watch another. |
| `state.json` | Last night's triage, used to see what changed. Committed so the history is visible in git. |
| `REPORT.md` | The latest report. |
