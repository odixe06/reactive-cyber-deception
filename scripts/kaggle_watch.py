"""Watch this project's Kaggle kernels until they finish, then pull each output.

    python scripts/kaggle_watch.py odixeuit/rcd-exp3-gptoss-s0 odixeuit/rcd-exp3-gptoss-s1 [--interval 120] [--no-pull]
Only pass kernels this project pushed (ledger: docs/operation/kaggle-runs.md); sessions of the user's
other projects on the same accounts are not ours to watch. Each kernel runs as its owner through
scripts/kaggle/kaggle_as.py; a finished kernel is pulled to kaggle/out/<slug>/ (log: <slug>.log there).
Prints one line per poll and exits when every kernel left RUNNING/QUEUED.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KS = ROOT / "scripts/kaggle"
PY = sys.executable


def as_owner(ref: str, *cmd: str, timeout: int = 120) -> subprocess.CompletedProcess:
    return subprocess.run([PY, str(KS / "kaggle_as.py"), ref.split("/")[0], "--", *cmd], cwd=ROOT,
                          capture_output=True, text=True, timeout=timeout)


def status(ref: str) -> str:
    try:
        out = as_owner(ref, "kaggle", "kernels", "status", ref).stdout
    except subprocess.TimeoutExpired:
        return "TIMEOUT"
    m = re.search(r"KernelWorkerStatus\.(\w+)", out)
    return m.group(1) if m else (out.strip().splitlines() or ["?"])[-1][:80]


def pull(ref: str) -> int:
    dest = ROOT / "kaggle/out" / ref.split("/")[1]
    r = as_owner(ref, PY, str(KS / "pull_kernel_output.py"), ref, "-p", str(dest), timeout=1800)
    print((r.stdout + r.stderr).strip().splitlines()[-1] if (r.stdout + r.stderr).strip() else "", flush=True)
    return r.returncode


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kernels", nargs="+", help="<owner>/<slug>")
    ap.add_argument("--interval", type=int, default=120)
    ap.add_argument("--no-pull", action="store_true")
    a = ap.parse_args()
    live = list(a.kernels)
    while live:
        states = {k: status(k) for k in live}
        print(time.strftime("%H:%M:%S"), " ".join(f"{k.split('/')[1]}={s}" for k, s in states.items()), flush=True)
        for k, s in states.items():
            if s in ("COMPLETE", "ERROR", "CANCELED", "CANCELLED", "CANCEL_ACKNOWLEDGED"):
                rc = 0 if a.no_pull else pull(k)
                print(f"{k}: {s}, pull exit {rc}", flush=True)
                if rc == 0:
                    live.remove(k)
        if live:
            time.sleep(a.interval)


if __name__ == "__main__":
    main()
