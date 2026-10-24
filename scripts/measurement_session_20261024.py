"""Clock validation, five selected reruns, or continuation of the approved network campaign.

Run by a transient systemd service whose ExecStartPre stops NTP and ExecStopPost restores it.
"""
from pathlib import Path
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rcd.netexp.campaign import runs

CLOCK = Path("/sys/devices/system/clocksource/clocksource0/current_clocksource")
SELECTED = [(2, "exp4 one_nosat", "exp4", "one_nosat_r2"),
            (2, "exp4 one_sat", "exp4", "one_sat_r2"),
            (2, "exp1 seq_sat", "exp1", "seq_sat_r2"),
            (3, "exp1_tls mqtt", "exp1_tls", "mqtt_r3"),
            (3, "exp1_tls h2 control", "exp1_tls_ctrl", "h2_r3")]
LOGS = ROOT / "results/logs/measurement_20261024"


def check_clock(seconds, destination, stop=None):
    assert CLOCK.read_text().strip() == "hyperv_clocksource_tsc_page"
    assert subprocess.run(["systemctl", "is-active", "--quiet", "systemd-timesyncd"]).returncode == 3
    def read():
        return {"realtime": time.time(), "monotonic": time.monotonic(),
                "raw": time.clock_gettime(time.CLOCK_MONOTONIC_RAW)}
    start = previous = read()
    block_start = start
    blocks = []
    steps = []
    with destination.open("w") as f:
        f.write(json.dumps({"event": "start", "values": start}) + "\n")
        f.flush()
        while time.monotonic() - start["monotonic"] < seconds:
            if stop is None:
                time.sleep(.05)
            elif stop.wait(.05):
                break
            now = read()
            delta = {k: now[k] - previous[k] for k in now}
            if abs(delta["realtime"] - delta["monotonic"]) > .05:
                steps.append(delta)
                f.write(json.dumps({"event": "step", "values": now, "deltas": delta}) + "\n")
            if now["monotonic"] - block_start["monotonic"] >= 10:
                error = (now["monotonic"] - block_start["monotonic"]) / (now["raw"] - block_start["raw"]) - 1
                blocks.append(error)
                f.write(json.dumps({"event": "rate_block", "error_pct": 100 * error}) + "\n")
                f.flush()
                block_start = now
            previous = now
        elapsed = {k: previous[k] - start[k] for k in start}
        rate_error = elapsed["monotonic"] / elapsed["raw"] - 1
        result = {"event": "end", "steps": len(steps), "elapsed": elapsed,
                  "monotonic_vs_raw_error_pct": 100 * rate_error}
        f.write(json.dumps(result) + "\n")
    print("CLOCK", result, flush=True)
    # 1000 ppm is a diagnostic gate, not a claim of clock calibration accuracy.
    assert not steps and abs(rate_error) < .001 and all(abs(e) < .001 for e in blocks), "Clock unstable; retain trial only, stop session"


def measured_run(run, destination, clock_log):
    if (destination / "meta.json").exists():
        return run()
    stop = threading.Event()
    with ThreadPoolExecutor(max_workers=1) as executor:
        monitor = executor.submit(check_clock, 1300, clock_log, stop)
        try:
            directory = run()
        finally:
            stop.set()
        try:
            monitor.result()
        except AssertionError:
            trial = ROOT / "results/trial" / destination.parent.name / "clock_instability_20261024" / destination.name
            trial.parent.mkdir(parents=True, exist_ok=True)
            assert not trial.exists(), trial
            if destination.exists():
                shutil.move(str(destination), str(trial))
            raise
    return directory


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=["clock", "rerun", "campaign"])
    args = ap.parse_args()
    os.chdir(ROOT)
    stop_file = ROOT / "results/campaign.stop"
    if args.stage == "campaign":
        stop_file.unlink(missing_ok=True)
    LOGS.mkdir(parents=True, exist_ok=True)
    sources = [ROOT / "compose.yaml", *sorted((ROOT / "rcd/netexp").glob("*.py")),
               *sorted((ROOT / "controller/config").glob("*.yaml")), ROOT / "lab/exp1.py", ROOT / "lab/exp1_tls_vm.py"]
    conditions = {"stage": args.stage, "started": time.time(), "clocksource": CLOCK.read_text().strip(),
                  "ntp": "stopped by transient systemd service; restored by ExecStopPost",
                  "cpu_affinity": sorted(os.sched_getaffinity(0)), "background_jobs": "left running; no CPU pinning",
                  "git_head": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
                  "source_sha256": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
                  "docker_images": subprocess.check_output(["docker", "image", "inspect", "rcd/lab:dev", "rcd/controller:dev", "rcd/ids:dev",
                                                            "--format", "{{.Id}}"], text=True).splitlines()}
    (LOGS / f"{args.stage}_conditions.json").write_text(json.dumps(conditions, indent=2) + "\n")
    print("Settling after stopping guest NTP: 60 seconds", flush=True)
    time.sleep(60)
    if args.stage == "campaign" and stop_file.exists():
        print("STOP during settling; no measurement started", flush=True)
        return
    check_clock(120, LOGS / f"{args.stage}_clock.jsonl")
    if args.stage == "clock":
        return
    if args.stage == "campaign":
        stop = stop_file
        for rep in range(1, 101):
            for label, run in runs(rep, 10, True):
                if stop.exists():
                    print("STOP before", rep, label, flush=True)
                    return
                assert CLOCK.read_text().strip() == "hyperv_clocksource_tsc_page"
                assert subprocess.run(["systemctl", "is-active", "--quiet", "systemd-timesyncd"]).returncode == 3
                # The runner's destination follows exactly the campaign's fixed labels.
                exp, case = label.split(" ", 1)
                if case.endswith(" control"):
                    exp, case = exp + "_ctrl", case.removesuffix(" control")
                destination = ROOT / "results/official" / exp / f"{case}_r{rep}"
                directory = measured_run(run, destination, LOGS / f"campaign_{exp}_{case}_r{rep}_clock.jsonl")
                assert (directory / "meta.json").is_file(), f"Incomplete run: {directory}"
                print(time.strftime("%Y-%m-%d %H:%M:%S"), rep, label, "complete", flush=True)
        return
    manifest_path = LOGS / "rerun_manifest.json"
    assert not manifest_path.exists(), "Review previous rerun attempt before retry"
    manifest = []
    # All bulk hashing happens before measurements; originals move only after a valid clock probe.
    for rep, label, exp, name in SELECTED:
        source = ROOT / "results/official" / exp / name
        target = ROOT / "results/trial" / exp / "host_load_20261024" / name
        assert (source / "meta.json").exists() and not target.exists(), source
        hashes = {}
        for file in sorted(source.rglob("*")):
            if file.is_file():
                with file.open("rb") as f:
                    hashes[str(file.relative_to(source))] = hashlib.file_digest(f, "sha256").hexdigest()
        manifest.append({"rep": rep, "label": label, "official": str(source.relative_to(ROOT)),
                         "archive": str(target.relative_to(ROOT)), "original_sha256": hashes})
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    for item in manifest:
        assert not (ROOT / "results/campaign.stop").exists(), "Owner stop file present"
        source, target = ROOT / item["official"], ROOT / item["archive"]
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(source), str(target))
        run = dict(runs(item["rep"], 10, True))[item["label"]]
        directory = measured_run(run, source, LOGS / f"rerun_{source.parent.name}_{source.name}_clock.jsonl")
        assert (directory / "meta.json").exists(), directory
        with (directory / "host_samples.csv").open() as f:
            cpu = [float(r["host_cpu_pct"]) for r in csv.DictReader(f)]
        item.update({"host_cpu_mean": sum(cpu) / len(cpu), "host_cpu_max": max(cpu), "finished": time.time()})
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
        print("RERUN", item["label"], "CPU mean", item["host_cpu_mean"], flush=True)


if __name__ == "__main__":
    main()
