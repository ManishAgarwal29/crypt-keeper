# Demo script (under 3 minutes)

Judges are not required to watch past three minutes, so the strongest moment comes first. Record the **live site**,
since that is what judges can open: `https://crypt-keeper.calmwater-33e05cb8.eastus2.azurecontainerapps.io/`.

The plan is to record four short clips and join them in an editor (Clipchamp is built into Windows 11): the
**site**, the **Kiro IDE**, the **Kiro Crew app** and a **closing card**. Cut the waiting while a run is in
progress, and keep every verdict at normal speed.

## Before recording

- [ ] **No smoke test in the 10 minutes before recording.** The public site allows 30 heavy requests per visitor per
      10 minutes. One take of this script uses about 10. If a run shows "too many requests", wait 10 minutes.
- [ ] **Wake the app.** It scales to zero, and the first page load after a pause took 29 s on 2026-12-02. About a
      minute before recording, open the URL and run `attrdict` once. Do not record that run.
- [ ] The hint under the form must say **"Proof of life will run on Python 3.12.x"**. If it says "not installed",
      the verdicts will read unverified.
- [ ] Browser at 1920x1080, zoom 110%, one tab, notifications off (Windows: Focus / Do not disturb), bookmarks bar hidden.
- [ ] Kiro IDE open on the repo with the `.kiro/` folder expanded in the explorer. Close other editors and terminals.
- [ ] Kiro Crew app open on the **Schedule** page with the `undertaker` job (`d5a5eb68`) and its successful run
      visible. If the app does not open, show `undertaker/crew-run-history.jsonl` in the IDE instead.
- [ ] `docs/gallery/09-honest-numbers.png` and `docs/gallery/01-graveyard.png` ready for the end.
- [ ] Only the four headstones run proof of life on the public site. Do not type another package in this take.
- [ ] Expected run times when warm: attrdict about 11 s, hyper 19 to 29 s, flask-restplus about 20 s.

## Shot list and narration

About 380 words. At a calm 140 words a minute that is 2:45, which leaves room for pauses on the verdicts.

The times match a pre-cut silent video (2:54, 1080p) recorded from the live site on 2026-12-02 by a scripted browser.
In that video the Kiro and Crew segments are a PowerShell session in the repo. The commands are typed on screen and
every output is the real output of that command, captured on 2026-12-03 (including the full test run, whose
5:34 wait is cut). The Crew lines come from the `kirocrew` CLI.

| Time | On screen | Say |
|---|---|---|
| 0:00 to 0:12 | The graveyard page, the four headstones | "Thousands of Python packages are abandoned, and when Python moves on, they break. Crypt Keeper digs one up, finds out why it died, fixes what it safely can, and runs it to prove it." |
| 0:12 to 0:36 | Click **attrdict**. The stages tick: Exhume, Autopsy, Resurrect, Proof of life. Hold on the red **Dead** card, then the green **Alive** card and **It lives!** | "attrdict, last released in 2019. Watch the ritual: exhume it from PyPI, run the autopsy, resurrect it, then run proof of life on the original and the revived package side by side. The original dies on one line, `from collections import Mapping`. The revived one: it lives." |
| 0:36 to 0:58 | Scroll to the **Autopsy report**, then the diff. Click **Download the revival (.zip)** | "The autopsy names the cause and the Python version that removed it. The fix is an exact text edit that keeps comments and formatting: `collections` becomes `collections.abc`. No AI writes this code, so every change can be explained and tested. One click downloads a git patch, the revived files and a report." |
| 0:58 to 1:23 | Click **hyper** (cut the wait). Hold on the test counts | "hyper, an HTTP/2 library from 2016. Before revival it can't even be imported. After revival it runs its own test suite: 95 tests pass. 13 still fail or error, and the screen says so. The proof is the package's own tests, not a claim." |
| 1:23 to 1:46 | Click **flask-restplus**. Hold on **Still dead** and **What to try next** | "It doesn't always work. flask-restplus needs a function that newer werkzeug removed. Capping werkzeug pulls in an old Flask that needs a MarkupSafe that no longer installs on Python 3.12. So it says still dead, shows the exact error, and suggests what to try next." |
| 1:46 to 2:21 | Terminal: `tree .kiro`, the 17 done tasks, `pytest` (1171 passed, 11 skipped), the safety hook, the auditor agent, `mcp.json` | "I built it entirely in Kiro. A spec with 8 requirements and 17 tasks set the order. Steering keeps the Coroner and Necromancer pure, so 58 of the 1,182 tests are property-based. Three hooks run the tests and a safety review on every sandbox edit, and that hook caught two security bugs I wrote. A read-only auditor agent found 12 issues, all fixed or documented. An MCP server, a skill and a power give Kiro the same exhumer the app uses." |
| 2:21 to 2:36 | Terminal: `kirocrew cron list` (job `d5a5eb68`), `kirocrew cron history` (success, 25.7 s), the Undertaker report with Flask-Cache | "Kiro Crew runs the Undertaker every night. It re-checks 14 abandoned packages and reports which ones can now be revived. Its first run flagged Flask-Cache, and the benchmark confirms that one comes back." |
| 2:36 to 2:48 | `09-honest-numbers.png` | "And the honest number: on a fresh list it had never seen, 5 of 14 dead packages came back, up from 3. It's a small sample, and the repo says so." |
| 2:48 to 2:54 | `01-graveyard.png` with the repo URL on top | "Crypt Keeper. Why it died, what it fixed, and the proof." |

If you are short of time, cut from the Kiro section first (drop the MCP sentence), never from the verdicts.

## Things not to say

- Do not say Crypt Keeper "revives X% of abandoned packages" without the denominator. The honest line is 5 of 14
  dead packages in a list nothing was tuned on (36%, interval 16% to 61%; the previous version got 3 of 14; see
  `docs/BENCHMARK.md`). The four headstones are the ones it was built on.
- Do not say the revival runs on Kiro Crew or uses an LLM. The Undertaker is a Crew **script** cron (job `d5a5eb68`);
  the revival itself is deterministic Python.
- Do not call the sandbox "secure". It is not a security boundary; the README says so.
- Do not say it reliably converts Python 2 code. It converts syntax with lib2to3 and the tests may still fail.
- Do not say the autopsy predicts every cause. It names Python 2 code and removed standard-library names. It does
  not name names a third-party dependency removed, or imports a package forgot to declare (see `docs/DIAGNOSIS.md`).
  The proof-of-life error is what shows those.
- Do not say the verdict proves the package works everywhere. It proves it imports and passes the tests that ran,
  on the stated Python.

## Recording and upload

- Record with OBS Studio (Display Capture) or Clipchamp's screen recorder. Record the voice over the clips
  afterwards if talking while clicking is hard. Keep the voice and the clicks in time with each other.
- Use no music, or only music from YouTube's Audio Library. No copyrighted music.
- Export at 1080p and check that the length is **under 3:00**.
- Upload to YouTube as **Public**. The form does not accept unlisted videos. Suggested title: "Crypt Keeper: reviving
  dead Python packages with Kiro (Kiroween 2026)". Put the live URL and the repo URL in the description.
- Open the video in a private window to check that it plays when you are signed out, then paste the URL into Devpost.

## Submission checklist

- [x] Category: **Frankenstein**.
- [x] Public GitHub repo with an MIT license; `/.kiro` committed and not in `.gitignore`.
- [x] Live app URL and testing notes in the Devpost form.
- [x] Kiro usage write-up (`docs/KIRO_USAGE.md`).
- [x] Social post and blog post published, URLs added.
- [ ] Demo video under 3 minutes, **Public** on YouTube, URL added.
- [ ] Submit before **Dec 4, 2:00 pm PT**.
