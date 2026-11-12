"""One frozen runner for baseline, grouped ablations, full and matched controls.

Pilot screens candidate module combinations on seq/nosat, two/sat and echo-ID.
Final method and ablations must be selected after empirical module screening.
Method failures are outcomes. Missing harness artefacts stop execution for audit.
"""
import argparse
from collections import Counter
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from experiments.exp1.baseline.prepare_source import prepare
from experiments.cpu_lock import verify_cpu_lock
from experiments.exp1.resources import verify_allocation, verify_startup
from experiments.exp1.host_policy import POLICY_PATH, load_policy, verify_host_policy
from rcd.netexp.run_exp1 import run_one, cpu_package_temperature_sensor
from rcd.netexp.measurement_guard import wait_until_cool
from rcd.netexp.analyze_exp1_integrity import audit_run
from experiments.exp1.study import (METHODS, CANDIDATES, CONTROLS, REQUEST_PPS, SATURATORS,
                                   SAT_PAYLOAD, SEED, folder, config, write_configs, environment, control_for)


def run_folder(root, task, rep):
    arm, case, env, probe = task
    base = root / folder(arm)
    if probe:
        base /= "probes/echo_lines"
    return base / f"{case}_{env}_r{rep}"


def tasks(stage, rep):
    rng = random.Random(SEED + rep)
    if stage == "baseline_diagnosis":
        return [("baseline", "one", "nosat", False),
                ("baseline_control", "one", "sat", False),
                ("baseline_control", "two", "sat", False)]
    if stage == "baseline_logging_diagnosis":
        return [("baseline_control", "one", "sat", False)]
    if stage in ("baseline_campaign", "baseline_runtime_validation", "full_campaign", "full_runtime_validation"):
        arms = ("full", "full_control") if stage.startswith("full_") else ("baseline", "baseline_control")
        blocks = [[(a, c, e, False) for a in arms]
                  for c in ("one", "two", "seq") for e in ("nosat", "sat")]
        blocks.append([(a, "seq", "nosat", True) for a in arms])
        for block in blocks:
            rng.shuffle(block)
        rng.shuffle(blocks)
        return [task for block in blocks for task in block]
    if stage == "timestamp_pilot":
        plan = [(a, "seq", "nosat", p) for a in ("full", "timestamp_clock", "full_control") for p in (False, True)]
        rng.shuffle(plan)
        return plan
    if stage in ("pilot", "screening"):
        methods = METHODS + CANDIDATES if stage == "screening" else METHODS
        plan = [(a, c, e, p) for a in methods for c,e,p in [("seq", "nosat", False), ("two", "sat", False), ("seq", "nosat", True)]]
        plan += [(a, "two", "sat", False) for a in CONTROLS]
        plan += [(a, "seq" if stage == "screening" else "one", "nosat", False) for a in CONTROLS]
        plan += [(a, "seq", "nosat", True) for a in ("baseline_control", "full_control")]
        rng.shuffle(plan)
        return plan
    if stage == "ablation_campaign":
        arms = ("full", "without_transport", "without_handover", "without_isolation", "full_control", "reactive_control")
        blocks = [[(arm, case, env, False) for arm in arms]
                  for case in ("one", "two", "seq") for env in ("nosat", "sat")]
        blocks.append([(arm, "seq", "nosat", True) for arm in arms])
        for block in blocks:
            rng.shuffle(block)
        rng.shuffle(blocks)
        return [task for block in blocks for task in block]
    blocks = []
    for env in ("nosat", "sat"):
        for clients in ("one", "two"):
            block = [(a, c, env, False) for a in METHODS for c in (("one", "seq") if clients == "one" else ("two",))]
            block += [(a, clients, env, False) for a in CONTROLS]
            rng.shuffle(block)
            blocks.append(block)
    echo = [(a, "seq", "nosat", True) for a in METHODS + ("baseline_control", "full_control")]
    rng.shuffle(echo)
    blocks.append(echo)
    rng.shuffle(blocks)
    return [task for block in blocks for task in block]


def continuation_first_rep(parent, current, allow_irq_renumbering=False):
    """Keep complete matched blocks; preserve a partial block without importing it."""
    previous = json.loads((parent / "manifest.json").read_text())
    if previous.get("measurement_guard") != current.get("measurement_guard"):
        raise RuntimeError("Continuation profile differs: measurement_guard")
    if previous.get("host_policy") != current.get("host_policy"):
        raise RuntimeError("Continuation profile differs: host_policy")
    old_resources = dict(previous.get('resource_profile') or {})
    new_resources = dict(current.get('resource_profile') or {})
    if allow_irq_renumbering:
        old_irq = old_resources.pop('irq_affinity', None)
        new_irq = new_resources.pop('irq_affinity', None)
        if not old_irq or not new_irq or Counter(old_irq.values()) != Counter(new_irq.values()):
            raise RuntimeError('Continuation profile differs: IRQ affinity distribution')
    if old_resources != new_resources:
        raise RuntimeError('Continuation profile differs: resource_profile')
    for field in ("stage", "seed", "count", "icmp", "images", "kernel", "clocksource", "host_python", "host_packages"):
        if previous[field] != current[field]:
            raise RuntimeError(f"Continuation profile differs: {field}")
    scheduler = "experiments/exp1/run.py"
    protocol = "experiments/exp1/screening_protocol.json"
    if previous["source_hashes"].keys() != current["source_hashes"].keys():
        raise RuntimeError("Continuation source inventory differs")
    for name, digest in previous["source_hashes"].items():
        if hashlib.sha256((parent / "source" / name).read_bytes()).hexdigest() != digest:
            raise RuntimeError(f"Previous snapshot modified: {name}")
        if name not in (scheduler, protocol) and current["source_hashes"][name] != digest:
            raise RuntimeError(f"Measurement source differs: {name}")
    old_protocol = json.loads((parent / "source" / protocol).read_text())
    new_protocol = json.loads((ROOT / protocol).read_text())
    for field in ("repetitions_per_cell", "total_runs", "owner_selection_policy"):
        old_protocol.pop(field, None)
        new_protocol.pop(field, None)
    if old_protocol != new_protocol:
        raise RuntimeError("Continuation changes methods, workloads or analysis endpoints")
    first = previous.get("first_rep", 1)
    while first <= previous.get("last_rep", previous["reps"]):
        runs = [run_folder(parent, task, first) for task in tasks(previous["stage"], first)]
        if not all(not (run / "environment_invalid.json").exists() and all((run / name).is_file() for name in
                       ("meta.json", "integrity_run.json", "allocation.json", "study.json")) for run in runs):
            break
        first += 1
    return first, previous


def platform_state():
    """Read-only fixed-profile provenance; never change power/CPU policy."""
    paths = {
        "cpu2_freq_khz": "/sys/devices/system/cpu/cpu2/cpufreq/scaling_cur_freq",
        "cpu2_governor": "/sys/devices/system/cpu/cpu2/cpufreq/scaling_governor",
        "cpu2_siblings": "/sys/devices/system/cpu/cpu2/topology/thread_siblings_list",
        "core_throttle_count": "/sys/devices/system/cpu/cpu2/thermal_throttle/core_throttle_count",
        "package_throttle_count": "/sys/devices/system/cpu/cpu2/thermal_throttle/package_throttle_count",
        "core_throttle_total_time_ms": "/sys/devices/system/cpu/cpu2/thermal_throttle/core_throttle_total_time_ms",
        "package_throttle_total_time_ms": "/sys/devices/system/cpu/cpu2/thermal_throttle/package_throttle_total_time_ms",
        "ac_online": "/sys/class/power_supply/ACAD/online",
    }
    sensor = cpu_package_temperature_sensor()
    return {"captured_at": time.time(),
            "package_temp_sensor": str(sensor) if sensor is not None else None,
            "package_temp_millideg": sensor.read_text().strip() if sensor is not None and sensor.exists() else None,
            **{name: Path(path).read_text().strip() if Path(path).exists() else None for name, path in paths.items()}}


def verify_resource_profile(run, expected_profile, phase='campaign_start'):
    actual = json.loads((run / 'cpu_lock.json').read_text())
    if actual != expected_profile:
        raise RuntimeError('Campaign CPU/IRQ/RAM/partition profile changed; preserve attempt')
    from scripts.exp1_kaggle_budget import CGROUP, verify_budget
    verify_budget()
    events = (CGROUP / 'cgroup.events').read_text().strip()
    (run / f'background_budget_{phase}.json').write_text(json.dumps({
        'cpu_max': (CGROUP / 'cpu.max').read_text().strip(),
        'cpus': (CGROUP / 'cpuset.cpus.effective').read_text().strip(),
        'io_max': (CGROUP / 'io.max').read_text().strip(),
        'cgroup_events': events}, indent=2) + '\n')


def locked_startup(run, expected_images, expected_command, expected_profile=None):
    verify_startup(run, expected_images, expected_command)
    verify_cpu_lock(run)
    verify_host_policy(run, 'before_workload')
    if expected_profile is not None:
        verify_resource_profile(run, expected_profile, 'before_workload')
    (run / "cpu_lock_before_workload.json").write_text((run / "cpu_lock.json").read_text())


def exclude_block(root, plan, rep, attempt, reason):
    """Preserve rejected raw outside the tree scanned by the scientific analyzer."""
    destination = ROOT / "results/trial/exp1/runtime_exclusions" / root.name / f"block{rep:02d}_attempt{attempt:02d}"
    destination.mkdir(parents=True, exist_ok=False)
    moved = []
    for block_rep, task in plan:
        source = run_folder(root, task, block_rep)
        if block_rep == rep and source.exists():
            relative = source.relative_to(root)
            target = destination / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(source), str(target))
            moved.append(str(relative))
    (destination / "exclusion.json").write_text(json.dumps({"cohort": str(root), "rep": rep,
        "attempt": attempt, "reason": reason, "runs": moved, "included_in_official_N": False}, indent=2) + "\n")
    return destination


def pause_environment(root, rep, reason):
    (root / "pause_checkpoint.json").write_text(json.dumps({"status": "paused_environment",
        "next_rep": rep, "reason": reason, "recorded_at": time.time(),
        "resume": "Use a new root and --continue-from; only complete matched blocks are inherited"}, indent=2) + "\n")
    subprocess.run(["docker", "stop", "rcd-controller", "rcd-ids", "rcd-lab"], capture_output=True, check=False)
    print("EXP1_ENVIRONMENT_PAUSED", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--stage", choices=["pilot", "timestamp_pilot", "screening", "baseline_diagnosis", "baseline_logging_diagnosis", "baseline_runtime_validation", "baseline_campaign", "full_runtime_validation", "full_campaign", "ablation_campaign", "campaign"], required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--continue-from", type=Path, help="new cohort after reboot; retain only complete previous blocks of the same stage")
    ap.add_argument('--allow-irq-renumbering', action='store_true',
                    help='Owner-approved continuation: compare IRQ affinity counts across boots; device identity may be unknown')
    ap.add_argument('--stop-on-operational-anomaly', action='store_true',
                    help='Pause on the first operational rejection without replacing its block')
    args = ap.parse_args()
    if args.allow_irq_renumbering and not args.continue_from:
        ap.error('--allow-irq-renumbering requires --continue-from')
    if args.stage == "campaign":
        raise RuntimeError("Final THL+Clock selected; validate baseline timeout/configuration and final grouped ablations before freezing official variants")
    if args.continue_from and (args.stage not in ("screening", "baseline_campaign", "ablation_campaign") or args.continue_from.resolve() == args.out.resolve()):
        ap.error("--continue-from requires screening/baseline_campaign/ablation_campaign and a different output root")
    prepare()
    cfg_paths = write_configs()
    root = args.out.resolve()
    root.mkdir(parents=True, exist_ok=True)
    verify_host_policy(root, 'campaign_start')
    verify_cpu_lock(root)
    expected_profile = json.loads((root / 'cpu_lock.json').read_text())
    if expected_profile['cpu_partition'] != 'root' or expected_profile['exclusive_cpus_effective'] != '2-7':
        raise RuntimeError('Selected Exp1 runtime requires root partition with exclusive CPU2-7')
    verify_resource_profile(root, expected_profile)
    load = json.loads((ROOT / "results/trial/exp1/icmp_capacity_20261105/selection.json").read_text())
    if load["selected_request_pps"] != REQUEST_PPS or load["confirmation_controls_qualified"] != 3:
        raise RuntimeError("No confirmed frozen load profile")
    protocol_name = {"baseline_diagnosis": "baseline/diagnostic_protocol.json",
                     "baseline_logging_diagnosis": "baseline/logging_diagnostic_protocol.json",
                     "baseline_runtime_validation": "baseline/runtime_validation_protocol.json",
                     "baseline_campaign": "baseline_protocol.json",
                     "full_runtime_validation": "full_protocol.json",
                     "full_campaign": "full_protocol.json",
                     "ablation_campaign": "ablation_protocol.json"}.get(args.stage, "screening_protocol.json")
    protocol_path = ROOT / "experiments/exp1" / protocol_name
    protocol = json.loads(protocol_path.read_text())
    limits = json.loads((ROOT / "experiments/measurement_limits.json").read_text())
    last_rep = 1 if args.stage in ("pilot", "timestamp_pilot", "baseline_diagnosis", "baseline_runtime_validation", "full_runtime_validation") else protocol["repetitions_per_cell"]
    if args.stage == "baseline_logging_diagnosis":
        last_rep = protocol["total_runs"]
    paths = [Path(__file__).resolve(), ROOT / "experiments/exp1/study.py", ROOT / "rcd/netexp/run_exp1.py",
             ROOT / "rcd/netexp/analyze_exp1_integrity.py", ROOT / "rcd/netexp/echo_server.py",
             ROOT / "rcd/netexp/snort_stats.py",
             ROOT / "rcd/netexp/latency_client.py", ROOT / "rcd/netexp/icmp_paced.py", ROOT / "lab/exp1.py",
             ROOT / "controller/rcd_controller/app.py", ROOT / "controller/rcd_controller/tcpstate.py",
             ROOT / "experiments/exp1/baseline/author_baseline.py", ROOT / "experiments/exp1/baseline/author_source_manifest.json",
             ROOT / "compose.yaml", ROOT / "experiments/exp1/compose.common.yaml", ROOT / "experiments/exp1/baseline/compose.yaml",
             ROOT / "controller/config/experiments/.gitkeep",
             ROOT / "experiments/exp1/screening_protocol.json",
             ROOT / "ids/run.sh",
             ROOT / "experiments/exp1/full/compose.yaml", ROOT / "experiments/exp1/baseline/snort.rules",
             ROOT / "experiments/exp1/baseline/prepare_source.py", ROOT / "experiments/exp1/resources.py"]
    paths += [ROOT / "experiments/cpu_lock.py", ROOT / "experiments/compose.locked.yaml",
              ROOT / "scripts/lock_cpus.sh", ROOT / "experiments/exp1/image_manifest.json",
              ROOT / "experiments/exp1/baseline_protocol.json", ROOT / "experiments/measurement_limits.json",
              ROOT / "rcd/netexp/measurement_guard.py"]
    paths += [ROOT / "experiments/exp1/host_policy.py", POLICY_PATH]
    paths += [ROOT / 'scripts/exp1_kaggle_budget.py', ROOT / 'scripts/exp1_scheduler_partition.py']
    paths += [ROOT / 'experiments/exp1/baseline_campaign.py']
    paths += [ROOT / "experiments/exp1" / folder(arm) / "compose.yaml" for arm in METHODS + CANDIDATES if arm not in ("baseline", "full")]
    paths += cfg_paths
    if args.stage in ("baseline_campaign", "baseline_diagnosis", "baseline_logging_diagnosis", "baseline_runtime_validation"):
        paths.append(protocol_path)
    if args.stage in ("baseline_logging_diagnosis", "baseline_runtime_validation"):
        paths.append(ROOT / "experiments/exp1/baseline/trial_logging_warning.compose.yaml")
    if args.stage == "baseline_logging_diagnosis":
        paths.append(ROOT / "experiments/exp1/baseline/trial_logging_info.compose.yaml")
    if args.stage in ("full_runtime_validation", "full_campaign"):
        paths += [protocol_path, ROOT / "experiments/exp1/full_campaign.py"]
    if args.stage == "ablation_campaign":
        paths += [protocol_path, ROOT / "experiments/exp1/full_campaign.py", ROOT / "experiments/exp1/ablation_campaign.py"]
    hashes = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    images = json.loads(subprocess.check_output(["docker", "image", "inspect", "rcd/controller:dev", "rcd/lab:dev", "rcd/ids:dev"], text=True))
    expected = dict(zip(("/rcd-controller", "/rcd-lab", "/rcd-ids"), (i["Id"] for i in images)))
    calibrated_images = json.loads((ROOT / "experiments/exp1/image_manifest.json").read_text())["images"]
    if expected != calibrated_images:
        raise RuntimeError("Image IDs differ from the fixed calibration profile")
    status = "official_baseline" if args.stage == "baseline_campaign" else "trial_baseline_diagnosis" if args.stage in ("baseline_diagnosis", "baseline_logging_diagnosis", "baseline_runtime_validation") else "trial_module_screening"
    if args.stage in ("full_runtime_validation", "full_campaign"):
        status = "official_full" if args.stage == "full_campaign" else "trial_full_runtime_validation"
    if args.stage == "ablation_campaign":
        status = "official_grouped_ablations_with_fresh_full_reference"
    manifest = {"stage": args.stage, "status": status, "seed": SEED, "count": 250,
                "startup_preflight_required": True,
                "cpu_lock_required": True,
                "stop_on_operational_anomaly": args.stop_on_operational_anomaly,
                "resource_profile": expected_profile,
                "measurement_guard": limits,
                "host_policy": load_policy(),
                "icmp": {"request_pps": REQUEST_PPS, "sources": SATURATORS, "payload": SAT_PAYLOAD},
                "boot_id": Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
                "kernel": os.uname().release, "images": expected, "source_hashes": hashes,
                "host_python": sys.version,
                "host_packages": {name: importlib.metadata.version(name) for name in ("numpy", "pandas", "dpkt", "psutil", "PyYAML")},
                "clocksource": Path("/sys/devices/system/clocksource/clocksource0/current_clocksource").read_text().strip()}
    first_rep = 1
    if args.continue_from:
        parent = args.continue_from.resolve()
        first_rep, previous = continuation_first_rep(parent, manifest, args.allow_irq_renumbering)
        manifest["continuation"] = {"parent": str(parent.relative_to(ROOT)), "parent_boot_id": previous["boot_id"],
                                    "parent_manifest_sha256": hashlib.sha256((parent / "manifest.json").read_bytes()).hexdigest(),
                                    "inherited_complete_reps": list(range(1, first_rep)),
                                    "analysis": "Report each boot separately; compare methods paired within each complete block. Do not pool raw cohorts silently."}
        if args.allow_irq_renumbering:
            manifest['continuation']['irq_comparison'] = {
                'policy': 'owner_approved_affinity_distribution_20261110',
                'previous': previous['resource_profile']['irq_affinity'],
                'current': manifest['resource_profile']['irq_affinity'],
                'limitation': 'Matching affinity counts does not prove per-device equivalence; legacy device identities unavailable. Within-boot guards remain exact.'}
    if first_rep > last_rep:
        raise RuntimeError("Previous complete blocks already meet the screening target")
    plan = [(rep, task) for rep in range(first_rep, last_rep+1) for task in tasks(args.stage, rep)]
    manifest.update(first_rep=first_rep, last_rep=last_rep, reps=last_rep-first_rep+1,
                    plan=[{"rep": rep, "arm": t[0], "case": t[1], "env": t[2], "echo_probe": t[3]} for rep,t in plan])
    if args.stage == "baseline_logging_diagnosis":
        for task in manifest["plan"]:
            task.update(default_log_level=protocol["default_log_levels"][task["rep"]-1],
                        logger_pair=(task["rep"]+1)//2)
    else:
        for task in manifest["plan"]:
            task.update(default_log_level=30)
    if (root / "manifest.json").exists() and json.loads((root / "manifest.json").read_text()) != manifest:
        raise RuntimeError("Campaign source/profile/boot changed; use a new root, preserve previous cohort")
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    for path in paths:
        frozen = root / "source" / path.relative_to(ROOT)
        frozen.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, frozen)
    mapping = {}
    for rep, task in plan:
        if task[0] not in METHODS + CANDIDATES:
            continue
        control_case = "seq" if task[3] or (args.stage in ("timestamp_pilot", "screening", "baseline_campaign", "baseline_runtime_validation", "full_campaign", "full_runtime_validation", "ablation_campaign") and task[1] == "seq") else "two" if task[1] == "two" else "one"
        control_arm = ("baseline_control" if task[0] == "baseline" else "full_control") if task[3] and args.stage != "ablation_campaign" else control_for(task[0])
        control = (control_arm, control_case, task[2], task[3])
        mapping[str(run_folder(root, task, rep).relative_to(root))] = str(run_folder(root, control, rep).relative_to(root))
    (root / "control_map.json").write_text(json.dumps(mapping, indent=2) + "\n")
    index = 0
    attempts = {}
    while index < len(plan):
        rep, task = plan[index]
        if any(hashlib.sha256(p.read_bytes()).hexdigest() != hashes[str(p.relative_to(ROOT))] for p in paths):
            raise RuntimeError("Frozen source changed while study was running")
        arm, case, env, probe = task
        target = run_folder(root, task, rep)
        if target.exists():
            if (target / "meta.json").exists() and not (target / "environment_invalid.json").exists():
                print(f"STUDY_PRESERVED {index+1}/{len(plan)} {target.relative_to(root)}", flush=True)
                index += 1
                continue
            raise RuntimeError(f"Incomplete run already exists; preserve and audit before retry: {target}")
        if not wait_until_cool(cpu_package_temperature_sensor(), limits, root / "runtime_wait.json"):
            pause_environment(root, rep, "admission_guard")
            return
        print(f"STUDY_RUN {index+1}/{len(plan)} {target.relative_to(root)}", flush=True)
        run_env = environment(arm, case)
        before = platform_state()
        if args.stage in ("baseline_logging_diagnosis", "baseline_runtime_validation"):
            if args.stage == "baseline_runtime_validation" or protocol["default_log_levels"][rep-1] == 30:
                run_env["COMPOSE_FILE"] += ":" + str(ROOT / "experiments/exp1/baseline/trial_logging_warning.compose.yaml")
            else:
                run_env["COMPOSE_FILE"] += ":" + str(ROOT / "experiments/exp1/baseline/trial_logging_info.compose.yaml")
        wanted = "rcd_controller.author_baseline" if arm in ("baseline", "baseline_control") else "rcd_controller.app"
        level = protocol["default_log_levels"][rep-1] if args.stage == "baseline_logging_diagnosis" else 30
        expected_cmd = ["ryu-manager"] + (["--default-log-level", "30"] if level == 30 else []) + ["--ofp-tcp-listen-port", "6653", wanted]
        run = run_one(case, env, rep, 250, SATURATORS, SATURATORS / REQUEST_PPS, target.parent,
                      extra_env=run_env, sat_mode="paced", sat_payload=SAT_PAYLOAD,
                      capture_drain_s=2.0, capture_snaplen=0, echo_lines=probe,
                      preflight=lambda run: locked_startup(run, expected, expected_cmd, expected_profile),
                      temperature_limit_c=limits["max_cpu_package_c"])
        verify_host_policy(run, 'after_workload')
        (run / "platform_state.json").write_text(json.dumps({"before": before, "after": platform_state()}, indent=2) + "\n")
        if (run / "environment_invalid.json").exists():
            attempts[rep] = attempts.get(rep, 0) + 1
            rejected = exclude_block(root, plan, rep, attempts[rep], json.loads((run / "environment_invalid.json").read_text()))
            print(f"STUDY_EXCLUDED_BLOCK {rep} attempt={attempts[rep]} {rejected}", flush=True)
            if args.stop_on_operational_anomaly or attempts[rep] >= limits["max_attempts_per_block"]:
                pause_environment(root, rep, "operational_anomaly" if args.stop_on_operational_anomaly else "admission_guard_attempt_limit")
                return
            index = next(i for i, (r, _) in enumerate(plan) if r == rep)
            continue
        if not (run / "meta.json").exists():
            raise RuntimeError(f"No run metadata; inspect preserved evidence: {run}")
        verify_allocation(run, expected)
        verify_cpu_lock(run)
        verify_resource_profile(run, expected_profile, 'after_workload')
        cmd = json.loads(subprocess.check_output(["docker", "inspect", "--format", "{{json .Config.Cmd}}", "rcd-controller"], text=True))
        if cmd != expected_cmd:
            raise RuntimeError(f"Wrong controller logging runtime: {cmd}")
        (run / "study.json").write_text(json.dumps({"arm": arm, "config": config(arm, case), "command": cmd}, indent=2) + "\n")
        for service in ("controller", "ids"):
            logs = subprocess.check_output(["docker", "logs", f"rcd-{service}"], stderr=subprocess.STDOUT, text=True)
            (run / f"{service}_stdout.txt").write_text(logs)
        integrity = audit_run(run)
        (run / "integrity_run.json").write_text(json.dumps(integrity, indent=2) + "\n")
        print(json.dumps({"run": str(run.relative_to(root)), "flows": [{k:f[k] for k in
              ("attacker", "correct_reply_count", "backend_missing_ids", "reply_id_mismatches", "header_fingerprint_changed", "handover_ports", "pcap_missing_sent_ids")} for f in integrity]}), flush=True)
        index += 1
    subprocess.run([sys.executable, "-m", "rcd.netexp.analyze_exp1_integrity", "--root", str(root)], cwd=ROOT, check=True)
    print("EXP1_STUDY_COMPLETE", flush=True)


if __name__ == "__main__":
    main()
