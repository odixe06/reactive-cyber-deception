"""Exp2 runner: one frozen harness for baseline, rebuild arms, candidates and matched controls.

    python -m experiments.exp2.run --stage preflight --out results/trial/exp2/<name>
    python -m experiments.exp2.run --stage trial --arms async hybrid_k10 prepare_70 --reps 3 --out results/trial/exp2/<name>
    python -m experiments.exp2.run --stage official --out results/official/exp2/<name>
Every arm uses the Exp1 locked hardware profile (CPU lock, host policy, pinned images, fixed
allocation, WARNING log level) and the same VM/workload. Method failures are outcomes;
harness or environment anomalies stop the cohort for audit. No retry-to-pass.
The official stage takes arms and repetitions from protocol.json only.
"""
import argparse
import hashlib
import importlib.metadata
import json
import csv
import os
from pathlib import Path
import random
import shlex
import shutil
import subprocess
import sys
import time

import psutil

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from experiments.cpu_lock import verify_cpu_lock
from experiments.exp1.host_policy import POLICY_PATH, load_policy, verify_host_policy
from experiments.exp1.resources import verify_allocation, verify_startup
from experiments.exp1.run import platform_state
from experiments.exp2 import analysis
from experiments.exp2.baseline.prepare_source import prepare
from experiments.exp2.study import (ALL, CONTROLS, COUNT, GOLDEN, SEED, command, compose_overlay,
                                    config, control_for, environment, lab_env, write_configs)
from rcd.netexp.measurement_guard import check_temperature, wait_until_cool
from rcd.netexp.run_exp1 import HostMonitor, cpu_package_temperature_sensor, fresh_run_dir, record_outcome, sh, start_stack

from scripts.exp1_kaggle_budget import verify_budget

PREFLIGHT = ("baseline", "baseline_control", "blocking_full", "rebuild_control")
PROTOCOL = ROOT / "experiments/exp2/protocol.json"


def plan(arms, reps, first_rep=1):
    """Matched blocks: every arm and its control once per repetition, order seeded."""
    tasks = []
    for rep in range(first_rep, reps + 1):
        block = list(dict.fromkeys(list(arms) + [control_for(a) for a in arms if a not in CONTROLS]))
        random.Random(SEED + rep).shuffle(block)
        tasks += [(rep, arm) for arm in block]
    return tasks


def locked_startup(run, images, arm, profile):
    verify_startup(run, images, command(arm))
    verify_cpu_lock(run)
    verify_host_policy(run, "before_workload")
    verify_budget()
    if json.loads((run / "cpu_lock.json").read_text()) != profile:
        raise RuntimeError("CPU/IRQ/RAM profile differs from cohort start; preserve attempt")
    (run / "cpu_lock_before_workload.json").write_text((run / "cpu_lock.json").read_text())


def run_one(root, arm, rep, images, profile, limits):
    run = root / arm / f"r{rep}"
    fresh_run_dir(run)
    relative = run.relative_to(ROOT)
    env = {"RUN_DIR": f"./{relative}", **environment(arm)}
    invocation = {"arm": arm, "count": COUNT, "lab_env": lab_env(arm), "rules": env["IDS_RULES"]}
    (run / "invocation.json").write_text(json.dumps(invocation, indent=2) + "\n")
    if not start_stack(run, env):
        return run
    try:
        locked_startup(run, images, arm, profile)
    except Exception as error:
        (run / "startup_error.txt").write_text(str(error) + "\n")
    sensor, limit = cpu_package_temperature_sensor(), limits["max_cpu_package_c"]
    if (run / "startup_error.txt").exists() or check_temperature(run, sensor, limit, "before_workload"):
        record_outcome(run, 1, invocation)
        sh("docker compose stop controller ids", env, check=False)
        return run
    before = platform_state()
    monitor = HostMonitor(run / "host_samples.csv", temperature_limit_c=limit)
    monitor.start()
    exports = " ".join(f"-e {k}={shlex.quote(v)}" for k, v in lab_env(arm).items())
    r = sh(f"docker exec {exports} rcd-lab timeout --verbose --signal=INT --kill-after=10s 1200s "
           f"python3 /work/lab/exp2.py --count {COUNT} --out /work/{relative}", env, check=False, timeout=1230)
    timed_out = r.returncode == 124 or "timeout: sending signal INT to command" in r.stderr
    monitor.stop.set()
    monitor.join(timeout=15)
    (run / "lab_stdout.txt").write_text(r.stdout + r.stderr)
    sh("docker compose stop controller ids", env, check=False)
    sh(f"docker exec rcd-lab chown -R {os.getuid()}:{os.getgid()} /work/{relative}", check=False)
    record_outcome(run, r.returncode, invocation, timed_out=timed_out)
    (run / "platform_state.json").write_text(json.dumps({"before": before, "after": platform_state()}, indent=2) + "\n")
    print(f"{arm}/r{rep}: exit={r.returncode}", flush=True)
    return run


def wait_until_quiet(guard, receipt):
    """Official admission: housekeeping CPUs (all but the measured CPU2-7) quiet for one window."""
    start = time.monotonic()
    while True:
        per_cpu = psutil.cpu_percent(interval=guard["admission_window_s"], percpu=True)
        load = sum(v for cpu, v in enumerate(per_cpu) if cpu not in range(2, 8)) / (len(per_cpu) - 6)
        ready, expired = load <= guard["max_mean_cpu_pct"], time.monotonic() - start >= guard["admission_timeout_s"]
        receipt.write_text(json.dumps({"status": "ready" if ready else "expired" if expired else "waiting",
                                       "housekeeping_cpu_pct": round(load, 1), "elapsed_s": time.monotonic() - start}, indent=2) + "\n")
        if ready or expired:
            return ready


def housekeeping_load(run, guard):
    """Mean housekeeping CPU over the workload, from the same samples as host_samples.csv."""
    values = [float(row["housekeeping_cpu_pct"]) for row in csv.DictReader((run / "host_samples.csv").open())]
    result = {"mean_cpu_pct": round(sum(values) / len(values), 2), "limit_cpu_pct": guard["max_mean_cpu_pct"]}
    result["within_limit"] = result["mean_cpu_pct"] <= result["limit_cpu_pct"]
    (run / "housekeeping_load.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def exclude_block(root, tasks, rep, limits, reason):
    """Official stage: preserve the whole matched block outside the analysed tree."""
    base = ROOT / "results/trial/exp2/runtime_exclusions" / root.name
    attempt = len(list(base.glob(f"block{rep:02d}_attempt*"))) + 1
    destination = base / f"block{rep:02d}_attempt{attempt:02d}"
    destination.mkdir(parents=True)
    moved = [arm for r, arm in tasks if r == rep and (root / arm / f"r{rep}").exists()]
    for arm in moved:
        (destination / arm).mkdir()
        shutil.move(str(root / arm / f"r{rep}"), str(destination / arm / f"r{rep}"))
    (destination / "exclusion.json").write_text(json.dumps({
        "cohort": str(root.relative_to(ROOT)), "rep": rep, "attempt": attempt, "reason": reason, "runs": moved,
        "attempts_allowed": limits["max_attempts_per_block"], "included_in_official_N": False}, indent=2) + "\n")
    return destination


def main(*, max_attempts_per_block=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stage", choices=["preflight", "trial", "official"], required=True)
    ap.add_argument("--arms", nargs="+", choices=ALL)
    ap.add_argument("--reps", type=int)
    ap.add_argument("--first-rep", type=int, default=1, help="First matched block after a verified prefix in another root")
    ap.add_argument("--stop-before", type=float, help="Unix time: stop before admitting another matched block")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    root = args.out.resolve()
    official = args.stage == "official"
    protocol = json.loads(PROTOCOL.read_text())
    if official and (args.arms or args.reps):
        ap.error("official arms and repetitions come from protocol.json")
    if official:
        args.arms, args.reps = protocol["arms"], protocol["repetitions_per_arm"]
    args.arms, args.reps = args.arms or list(PREFLIGHT), args.reps or 1
    if not 1 <= args.first_rep <= args.reps:
        ap.error("--first-rep must be between 1 and the final repetition")
    output_root = ROOT / f"results/{'official' if official else 'trial'}/exp2"
    demo_trial = args.stage == "trial" and ROOT / "submission/demo/runs" in root.parents
    if output_root not in root.parents and not demo_trial:
        ap.error("use results/official/exp2/ for official, results/trial/exp2/ for preflight/trial, "
                 "or submission/demo/runs/ for demo trials")
    source = prepare()
    cfg_paths = write_configs()
    tasks = plan(args.arms, args.reps, args.first_rep)
    root.mkdir(parents=True, exist_ok=True)
    limits = json.loads((ROOT / "experiments/measurement_limits.json").read_text())
    if official and max_attempts_per_block is not None:
        limits["max_attempts_per_block"] = max_attempts_per_block

    images = json.loads(subprocess.check_output(["docker", "image", "inspect", "rcd/controller:dev", "rcd/lab:dev", "rcd/ids:dev"], text=True))
    images = dict(zip(("/rcd-controller", "/rcd-lab", "/rcd-ids"), (i["Id"] for i in images)))
    if images != json.loads((ROOT / "experiments/exp1/image_manifest.json").read_text())["images"]:
        raise RuntimeError("Image IDs differ from the fixed calibration profile")
    # The lock check inspects the containers: bring the stack up once before the first run.
    if not start_stack(root, environment(tasks[0][1])):
        raise RuntimeError(f"Stack did not start: {root / 'error.txt'}")
    verify_host_policy(root, "campaign_start")
    verify_cpu_lock(root)
    verify_budget()
    verify_allocation(root, images)
    profile = json.loads((root / "cpu_lock.json").read_text())
    if profile["cpu_partition"] != "root" or profile["exclusive_cpus_effective"] != "2-7":
        raise RuntimeError("Exp2 uses the Exp1 runtime: root partition with exclusive CPU2-7")

    paths = [Path(__file__).resolve(), ROOT / "experiments/exp2/study.py", ROOT / "experiments/exp2/analysis.py",
             ROOT / "experiments/exp2/compose.common.yaml", ROOT / "experiments/exp2/rebuild.compose.yaml",
             ROOT / "experiments/exp2/baseline/compose.yaml", ROOT / "experiments/exp2/baseline/author_kvm_baseline.py",
             ROOT / "experiments/exp2/baseline/author_source_manifest.json", ROOT / "experiments/exp2/baseline/prepare_source.py",
             source / "tcp_redirection.py", source / "tcp_util.py",
             ROOT / "controller/rcd_controller/app.py", ROOT / "controller/rcd_controller/tcpstate.py",
             ROOT / "lab/exp2.py", ROOT / "lab/exp1.py", ROOT / "lab/clone_manager.py", ROOT / "rcd/netexp/latency_client.py",
             ROOT / "rcd/netexp/run_exp1.py", ROOT / "rcd/netexp/measurement_guard.py", ROOT / "ids/run.sh",
             ROOT / "compose.yaml", ROOT / "experiments/compose.locked.yaml", ROOT / "experiments/cpu_lock.py",
             ROOT / "scripts/lock_cpus.sh", ROOT / "experiments/exp1/image_manifest.json",
             ROOT / "experiments/exp1/resources.py", ROOT / "experiments/exp1/host_policy.py", POLICY_PATH,
             ROOT / "experiments/measurement_limits.json", ROOT / "scripts/exp1_kaggle_budget.py"] + cfg_paths
    paths += [PROTOCOL] if official else []
    hashes = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    golden = ROOT / GOLDEN.removeprefix("/work/")
    manifest = {"stage": args.stage, "status": "official_exp2_baseline_full_ablation" if official else "trial_exp2_method_search",
                "protocol": protocol if official else None, "seed": SEED, "count": COUNT,
                "arms": args.arms, "reps": args.reps, "first_rep": args.first_rep,
                "plan": [{"rep": rep, "arm": arm} for rep, arm in tasks],
                "default_log_level": 30, "resource_profile": profile, "measurement_guard": limits,
                "host_policy": load_policy(), "images": images, "source_hashes": hashes,
                "golden_image": {"path": GOLDEN, "bytes": golden.stat().st_size, "mtime": golden.stat().st_mtime},
                "boot_id": Path("/proc/sys/kernel/random/boot_id").read_text().strip(), "kernel": os.uname().release,
                "host_python": sys.version,
                "host_packages": {name: importlib.metadata.version(name) for name in ("numpy", "pandas", "dpkt", "psutil", "PyYAML")},
                "clocksource": Path("/sys/devices/system/clocksource/clocksource0/current_clocksource").read_text().strip()}
    if (root / "manifest.json").exists() and json.loads((root / "manifest.json").read_text()) != manifest:
        raise RuntimeError("Cohort source/profile/boot/plan changed; use a new root, preserve the previous cohort")
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    for path in paths:
        frozen = root / "source" / path.relative_to(ROOT)
        frozen.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, frozen)
    (root / "control_map.json").write_text(json.dumps({a: control_for(a) for a in ALL if a not in CONTROLS}, indent=2) + "\n")

    index = 0
    while index < len(tasks):
        rep, arm = tasks[index]
        if args.stop_before and time.time() >= args.stop_before and (index == 0 or tasks[index - 1][0] != rep):
            analysis.cohort(root)
            (root / "scheduled_pause.json").write_text(json.dumps({"stop_before": args.stop_before, "next_rep": rep, "time": time.time()}, indent=2) + "\n")
            subprocess.run(["docker", "stop", "rcd-controller", "rcd-ids", "rcd-lab"], capture_output=True, check=False)
            print("EXP2_SCHEDULED_PAUSE", flush=True)
            return
        index += 1
        if any(hashlib.sha256(p.read_bytes()).hexdigest() != hashes[str(p.relative_to(ROOT))] for p in paths):
            raise RuntimeError("Frozen source changed while the cohort was running")
        target = root / arm / f"r{rep}"
        if target.exists():
            if (target / "study.json").exists():
                print(f"EXP2_PRESERVED {index}/{len(tasks)} {arm}/r{rep}", flush=True)
                continue
            raise RuntimeError(f"Incomplete run already exists; preserve and audit before retry: {target}")
        if official and len(list((ROOT / "results/trial/exp2/runtime_exclusions" / root.name).glob(f"block{rep:02d}_attempt*"))) >= limits["max_attempts_per_block"]:
            raise RuntimeError(f"Block {rep}: attempt limit reached; campaign paused")
        if not wait_until_cool(cpu_package_temperature_sensor(), limits, root / "runtime_wait.json"):
            raise RuntimeError("Admission guard: CPU package did not cool; cohort paused")
        if official and not wait_until_quiet(protocol["housekeeping_guard"], root / "housekeeping_wait.json"):
            raise RuntimeError("Admission guard: housekeeping CPUs stayed busy; free the machine, then rerun the same command")
        print(f"EXP2_RUN {index}/{len(tasks)} {arm}/r{rep}", flush=True)
        run = run_one(root, arm, rep, images, profile, limits)
        if (run / "environment_invalid.json").exists() or (run / "startup_error.txt").exists() or not (run / "meta.json").exists():
            subprocess.run(["docker", "stop", "rcd-controller", "rcd-ids", "rcd-lab"], capture_output=True, check=False)
            if official:
                run = exclude_block(root, tasks, rep, limits, f"operational anomaly in {arm}/r{rep}")
            raise RuntimeError(f"Operational anomaly; evidence preserved, cohort stopped for audit: {run}")
        if official and not housekeeping_load(run, protocol["housekeeping_guard"])["within_limit"]:
            destination = exclude_block(root, tasks, rep, limits, f"housekeeping CPU load above limit in {arm}/r{rep}")
            print(f"EXP2_BLOCK_EXCLUDED rep={rep} {destination.relative_to(ROOT)}", flush=True)
            index = next(i for i, (r, _) in enumerate(tasks) if r == rep)
            continue
        verify_host_policy(run, "after_workload")
        verify_allocation(run, images)
        verify_cpu_lock(run)
        for service in ("controller", "ids"):
            logs = subprocess.run(["docker", "logs", f"rcd-{service}"], capture_output=True, text=True)
            (run / f"{service}_stdout.txt").write_text(logs.stdout + logs.stderr)
        (run / "study.json").write_text(json.dumps({"arm": arm, "config": config(arm), "command": command(arm),
                                                    "compose": str(compose_overlay(arm)), "lab_env": lab_env(arm)}, indent=2) + "\n")
        metrics = analysis.run_metrics(run)
        (run / "metrics_run.json").write_text(json.dumps(metrics, indent=2) + "\n")
        print(json.dumps({k: metrics[k] for k in ("alert_request_id", "first_clone_request_id", "lost", "pause_ms",
                                                   "victim_post_alert_requests", "requests_missing", "requests_duplicated",
                                                   "rst_seen", "server_retrans", "kpi2_ready_s")}), flush=True)
    analysis.cohort(root)
    print("EXP2_COHORT_COMPLETE", flush=True)


if __name__ == "__main__":
    main()
