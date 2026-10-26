"""Run one trial command on native Linux, pausing this checkout's generator/watchers.

python scripts/isolated_trial.py --out results/trial/<experiment>/session -- <command> ...
Does not change NTP/clocksource. Always resumes paused jobs on normal exit or signals.
"""
import argparse
import json
import os
import signal
import subprocess
import threading
import time
from pathlib import Path

import psutil


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--profile-processes", action="store_true", help="trial: top process CPU once/second, names only (no args/secrets)")
    ap.add_argument("command", nargs=argparse.REMAINDER)
    args = ap.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        ap.error("command required after --")
    args.out.mkdir(parents=True, exist_ok=True)
    root = Path(__file__).resolve().parents[1]
    paused, kinds, samples, stop = [], {}, [], threading.Event()

    def interrupted(signum, frame):
        raise KeyboardInterrupt

    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, interrupted)

    def monitor():
        psutil.cpu_percent()
        previous, last_profile = {}, time.monotonic()
        while not stop.wait(.05):
            samples.append((time.time(), time.monotonic(), time.clock_gettime(time.CLOCK_MONOTONIC_RAW),
                            psutil.cpu_percent()))
            now = time.monotonic()
            if args.profile_processes and now - last_profile >= 1:
                current, rows = {}, []
                for proc in psutil.process_iter(["pid", "name", "ppid", "cpu_times", "create_time"], ad_value=None):
                    info = proc.info
                    if info["cpu_times"] is None or info["create_time"] is None:
                        continue
                    key = (info["pid"], info["create_time"])
                    current[key] = info["cpu_times"].user + info["cpu_times"].system
                    if key in previous:
                        rows.append({"pid": info["pid"], "name": info["name"], "ppid": info["ppid"],
                            "cpu_one_core_pct": 100 * (current[key] - previous[key]) / (now - last_profile)})
                rows.sort(key=lambda row: row["cpu_one_core_pct"], reverse=True)
                with (args.out / "process_cpu.jsonl").open("a") as fh:
                    fh.write(json.dumps({"t": time.time(), "interval_s": now-last_profile, "top": rows[:10]}) + "\n")
                previous, last_profile = current, now

    status = 1
    metadata = {"command": command, "started": time.time(), "host": os.uname().release,
                "clocksource": Path("/sys/devices/system/clocksource/clocksource0/current_clocksource").read_text().strip(),
                "ntp_changed": False}
    metadata["process_profile"] = args.profile_processes
    thread = threading.Thread(target=monitor, daemon=True)
    try:
        for proc in psutil.process_iter(["pid", "cmdline", "cwd"]):
            cmdline = proc.info["cmdline"] or []
            kind = "generator" if "rcd.honeydata.generate" in cmdline else "watcher" if any(
                arg in ("scripts/kaggle_watch.py", str(root / "scripts/kaggle_watch.py")) for arg in cmdline) else None
            if kind and proc.info["cwd"] == str(root):
                try:
                    proc.suspend()
                except psutil.NoSuchProcess:
                    continue
                paused.append(proc)
                kinds[proc.pid] = kind
        metadata["paused_generator_pids"] = [p.pid for p in paused if kinds[p.pid] == "generator"]
        metadata["paused_watcher_pids"] = [p.pid for p in paused if kinds[p.pid] == "watcher"]
        metadata["paused_background_pids"] = [p.pid for p in paused]
        thread.start()
        with (args.out / "command.log").open("w") as log:
            status = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT).returncode
    finally:
        stop.set()
        if thread.is_alive():
            thread.join()
        for proc in paused:
            try:
                proc.resume()
            except psutil.NoSuchProcess:
                pass
        metadata.update(finished=time.time(), exit_code=status,
                        resumed_generator_pids=[p.pid for p in paused if kinds[p.pid] == "generator"],
                        resumed_background_pids=[p.pid for p in paused])
        if len(samples) > 1:
            first, last = samples[0], samples[-1]
            offsets = [s[0] - s[1] for s in samples]
            steps = [b - a for a, b in zip(offsets, offsets[1:]) if abs(b - a) > .05]
            error = (last[1] - first[1]) / (last[2] - first[2]) - 1
            metadata.update(clock_steps=steps, monotonic_vs_raw_error_pct=100 * error,
                            clock_ok=not steps and abs(error) < .001,
                            host_cpu_mean=sum(s[3] for s in samples) / len(samples))
        (args.out / "conditions.json").write_text(json.dumps(metadata, indent=2))
        print(json.dumps(metadata, indent=2), flush=True)
    raise SystemExit(status or (0 if metadata.get("clock_ok") else 1))


if __name__ == "__main__":
    main()
