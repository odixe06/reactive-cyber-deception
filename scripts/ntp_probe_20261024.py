"""Owner-approved 90-second NTP pause; restore NTP even on interruption."""
import json
from pathlib import Path
import signal
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/trial/exp1_tls/clock_diag_20261024"
PREFIX = ["docker", "run", "--rm", "--privileged", "--pid=host", "--entrypoint", "nsenter",
          "rcd/lab:dev", "-t", "1", "-m", "-p", "--"]
CLOCKS = {"realtime": time.CLOCK_REALTIME, "monotonic": time.CLOCK_MONOTONIC,
          "raw": time.CLOCK_MONOTONIC_RAW, "boottime": time.CLOCK_BOOTTIME}


def host(*args):
    return subprocess.run(PREFIX + list(args), check=True, capture_output=True, text=True).stdout.strip()


def clocks():
    return {key: time.clock_gettime(clock) for key, clock in CLOCKS.items()}


def interrupted(signum, frame):
    raise KeyboardInterrupt(f"signal {signum}")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    assert host("systemctl", "is-active", "systemd-timesyncd") == "active"
    assert not (OUT / "ntp_off_probe.jsonl").exists(), "Inspect previous probe before retry"
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, interrupted)
    # Independent restore if the probing process is killed; removed after normal restoration.
    guard = "rcd-ntp-restore-20261024"
    host("systemd-run", f"--unit={guard}", "--on-active=120s", "/usr/bin/systemctl", "start", "systemd-timesyncd")
    before = host("timedatectl", "timesync-status")
    (OUT / "ntp_before.txt").write_text(before + "\n")
    try:
        host("systemctl", "stop", "systemd-timesyncd")
        print("NTP stopped; probing 90 seconds", flush=True)
        with (OUT / "ntp_off_probe.jsonl").open("w") as fh:
            def emit(value):
                fh.write(json.dumps(value) + "\n")
                fh.flush()
            start = previous = clocks()
            emit({"event": "start", "values": start, "ntp": "stopped",
                  "clocksource": Path("/sys/devices/system/clocksource/clocksource0/current_clocksource").read_text().strip()})
            while time.monotonic() - start["monotonic"] < 90:
                time.sleep(.05)
                now = clocks()
                deltas = {key: now[key] - previous[key] for key in CLOCKS}
                if abs(deltas["realtime"] - deltas["monotonic"]) > .05:
                    emit({"event": "step", "values": now, "deltas": deltas})
                previous = now
            emit({"event": "end", "elapsed": {key: previous[key] - start[key] for key in CLOCKS}})
    finally:
        host("systemctl", "start", "systemd-timesyncd")
        active = host("systemctl", "is-active", "systemd-timesyncd")
        (OUT / "ntp_restored.txt").write_text(f"{time.time()} systemd-timesyncd={active}\n")
        print("NTP restored:", active, flush=True)
        host("systemctl", "stop", guard + ".timer")


if __name__ == "__main__":
    main()
