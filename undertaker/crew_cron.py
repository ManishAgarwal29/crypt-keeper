"""Kiro Crew cron shim for the Undertaker. Standard library only.

Crew runs a script cron with its own Python and requires the script to live under ~/.kiro/crew/crons/. The Undertaker
needs the backend's dependencies (httpx, pydantic, packaging), which Crew's Python does not have, so this shim does not
import it: it runs `undertaker/undertake.py` with a Python that has them, and passes its report back to Crew.

Install (this file is copied, not linked, because Crew only runs scripts from its own folder):
    copy undertaker/crew_cron.py %USERPROFILE%/.kiro/crew/crons/undertaker.py
Register:
    kirocrew cron add "undertaker" "Re-triage the Crypt Keeper watchlist" --cron "0 3 * * *" --timezone "Asia/Kolkata"
        --script ~/.kiro/crew/crons/undertaker.py:run --no-persistent-session --minimal-context

Set CRYPT_KEEPER_PROJECT and CRYPT_KEEPER_PYTHON to override the paths below on another machine.
"""
import os
import subprocess
import sys

PROJECT = os.environ.get("CRYPT_KEEPER_PROJECT", r"C:\Users\ASUS\Desktop\ai-dlc-session\Hackathon\Kiroween2026\crypt-keeper")
PYTHON = os.environ.get("CRYPT_KEEPER_PYTHON", r"C:\Users\ASUS\AppData\Local\Programs\Python\Python311\python.exe")
TIMEOUT_SECONDS = 900  # 14 packages take about 30 s; this only stops a hung network call


def run(*args, **kwargs):
    """Crew calls this with a context argument, which is not needed. Raises if the Undertaker fails, so Crew logs an Error."""
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    proc = subprocess.run(
        [PYTHON, os.path.join(PROJECT, "undertaker", "undertake.py")],
        cwd=PROJECT, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=TIMEOUT_SECONDS,
    )
    print(proc.stdout.strip())
    if proc.returncode != 0:
        print(proc.stderr.strip()[-2000:], file=sys.stderr)
        raise RuntimeError(f"The Undertaker exited with status {proc.returncode}")
    return proc.stdout.strip()


if __name__ == "__main__":
    run()
