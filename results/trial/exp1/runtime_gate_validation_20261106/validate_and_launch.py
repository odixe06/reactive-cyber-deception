"""Live operational preflight, then a fresh canonical baseline in a new process."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from experiments.exp1.run import locked_startup
from experiments.exp1.resources import verify_allocation
from experiments.cpu_lock import verify_cpu_lock
from experiments.exp1.study import environment
from rcd.netexp import run_exp1
from rcd.netexp.analyze_exp1_integrity import audit_run, run_metrics
from rcd.netexp.measurement_guard import wait_until_cool

TRIAL = Path(__file__).resolve().parent
OFFICIAL = ROOT / "results/official/exp1/paper_baseline_locked_20261106"
LIMITS = json.loads((ROOT / "experiments/measurement_limits.json").read_text())
IMAGES = json.loads((ROOT / "experiments/exp1/image_manifest.json").read_text())["images"]
CMD = ["ryu-manager", "--default-log-level", "30", "--ofp-tcp-listen-port", "6653", "rcd_controller.author_baseline"]
FROZEN = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
          for p in [ROOT / "experiments/exp1/run.py", ROOT / "rcd/netexp/run_exp1.py",
                    ROOT / "rcd/netexp/measurement_guard.py", ROOT / "experiments/measurement_limits.json"]}


def execute(folder):
    return run_exp1.run_one("one", "nosat", 1, 250, 30, .015, TRIAL / folder,
                           extra_env=environment("baseline", "one"), sat_mode="paced",
                           sat_payload=56, capture_drain_s=2, capture_snaplen=0,
                           preflight=lambda run: locked_startup(run, IMAGES, CMD),
                           temperature_limit_c=LIMITS["max_cpu_package_c"])


def main():
    os.chdir(ROOT)
    assert not (OFFICIAL / "manifest.json").exists(), "Official root must be fresh"
    sensor = run_exp1.cpu_package_temperature_sensor()
    assert wait_until_cool(sensor, LIMITS, TRIAL / "admission.json"), "Admission not ready"
    valid = execute("admitted")
    assert not (valid / "environment_invalid.json").exists(), "Admitted preflight hit guard; preserve it, do not launch"
    assert json.loads((valid / "outcome.json").read_text())["completed"]
    verify_allocation(valid, IMAGES)
    verify_cpu_lock(valid)
    flows = audit_run(valid)
    assert all(f["correct_reply_count"] == 250 and not f["pcap_missing_sent_ids"] for f in flows)
    metric_names = sorted(run_metrics(valid, TRIAL, flows))
    assert not any("temperature" in name or "throttle" in name for name in metric_names)

    fake = TRIAL / "injected_sensor_millideg.txt"
    fake.write_text("91000")
    with patch.object(run_exp1, "cpu_package_temperature_sensor", lambda: fake):
        rejected = execute("startup_rejection")
    assert (rejected / "environment_invalid.json").exists()
    assert not (rejected / "meta.json").exists() and not (rejected / "host_samples.csv").exists()

    fake.write_text("70000")
    observed = TRIAL / "running_rejection/one_nosat_r1/host_samples.csv"
    injected = threading.Event()

    def trigger():
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline and not observed.exists():
            time.sleep(.05)
        if observed.exists():
            time.sleep(1)
            fake.write_text("91000")
            injected.set()

    worker = threading.Thread(target=trigger, daemon=True)
    worker.start()
    with patch.object(run_exp1, "cpu_package_temperature_sensor", lambda: fake):
        rejected = execute("running_rejection")
    worker.join(timeout=2)
    assert injected.is_set()
    event = json.loads((rejected / "environment_invalid.json").read_text())
    assert event["phase"] == "workload"
    assert not json.loads((rejected / "outcome.json").read_text())["completed"]
    assert subprocess.check_output(["docker", "inspect", "--format", "{{.State.Running}}", "rcd-lab"], text=True).strip() == "false"
    assert run_exp1.cpu_package_temperature_sensor() != fake
    assert all(hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest for name, digest in FROZEN.items())
    (TRIAL / "verification.json").write_text(json.dumps({
        "admitted_original_workload": True, "startup_gate_prevented_traffic": True,
        "midworkload_gate_killed_actual_lab": True, "fake_sensor_restored": True,
        "unchanged_source_hashes": FROZEN, "official_imported_samples": 0,
        "scientific_metric_names_unchanged": metric_names,
    }, indent=2) + "\n")
    print("RUNTIME_GUARD_PREFLIGHT_COMPLETE", flush=True)
    subprocess.run([sys.executable, "-m", "experiments.exp1.run", "--stage", "baseline_campaign",
                    "--out", str(OFFICIAL)], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
