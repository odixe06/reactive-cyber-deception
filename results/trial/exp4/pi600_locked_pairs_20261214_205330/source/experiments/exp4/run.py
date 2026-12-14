"""Run Exp4 on a fixed PC surrogate profile with baseline or Full."""

import argparse
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

import pandas as pd

from experiments.cpu_lock import verify_cpu_lock
from experiments.exp1.baseline.prepare_source import prepare
from experiments.exp1.host_policy import POLICY_PATH, verify_host_policy
from experiments.exp1.study import REQUEST_PPS, environment
from experiments.exp2.run import housekeeping_load, wait_until_quiet
from rcd.netexp.aggregate import write as aggregate
from rcd.netexp.analyze_exp1_integrity import audit_run, run_metrics
from rcd.netexp.measurement_guard import wait_until_cool
from rcd.netexp.run_exp1 import ROOT, cpu_package_temperature_sensor, run_one, sh
from scripts.exp1_kaggle_budget import verify_budget

HERE = Path(__file__).resolve().parent
LIMITS_PATH = ROOT / "experiments/measurement_limits.json"
IMAGE_PATH = ROOT / "experiments/exp1/image_manifest.json"
PROTOCOL_PATH = HERE / "protocol.json"
RULES = "/paper-exp4/snort.rules"
COMMAND = ["ryu-manager", "--default-log-level", "30", "--ofp-tcp-listen-port", "6653",
           "rcd_controller.author_baseline"]
FULL_COMMAND = [*COMMAND[:-1], "rcd_controller.app"]
RAW_FILES = ("meta.json", "host_samples.csv", "controller/samples.csv", "controller/events.csv",
             "a1.pcap", "rtt_a1.csv", "victim.csv", "honey.csv")


def read(path):
    return json.loads(path.read_text())


def write(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


def digests(paths):
    return {str(path.relative_to(ROOT)): sha256(path.read_bytes()).hexdigest() for path in paths}


def exclude_attempt(run, reason):
    base = ROOT / "results/trial/exp4/runtime_exclusions" / run.parent.name
    attempt = len(list(base.glob(f"{run.name}_attempt*"))) + 1
    target = base / f"{run.name}_attempt{attempt:02d}"
    base.mkdir(parents=True, exist_ok=True)
    run.rename(target)
    write(target / "exclusion.json", {"reason": reason, "original_run": str(run.relative_to(ROOT)),
                                     "included_in_official_n": False})
    return attempt


def boot_profile():
    return {
        "boot_id": Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
        "kernel": os.uname().release,
        "clocksource": Path("/sys/devices/system/clocksource/clocksource0/current_clocksource").read_text().strip(),
    }


def verify_stack(run, phase, profile, images, quota, period, *, command=COMMAND):
    verify_cpu_lock(run)
    verify_host_policy(run, phase)
    verify_budget()
    actual_profile = read(run / "cpu_lock.json")
    write(run / f"cpu_lock_{phase}.json", actual_profile)
    if actual_profile["cpu_partition"] != "root" or (profile and actual_profile != profile):
        raise RuntimeError("CPU/IRQ/memory partition differs from campaign start")
    records = json.loads(subprocess.check_output(["docker", "inspect", *images], text=True))
    allocation = {}
    for record in records:
        name, config, host = record["Name"], record["Config"], record["HostConfig"]
        controller = name == "/rcd-controller"
        cpus, memory = ("2" if controller else "4-7"), (1 if name == "/rcd-ids" else 4) * 2**30
        cpu = (quota, period) if controller else (0, 0)
        actual = {"image": record["Image"], "cpuset": host["CpusetCpus"], "memory": host["Memory"],
                  "memory_swap": host["MemorySwap"], "cpu_quota": host["CpuQuota"],
                  "cpu_period": host["CpuPeriod"], "running": record["State"]["Running"]}
        allocation[name] = actual
        write(run / f"allocation_{phase}.json", allocation)
        if (actual["image"], actual["cpuset"], actual["memory"], actual["memory_swap"],
                actual["cpu_quota"], actual["cpu_period"]) != (images[name], cpus, memory, memory, *cpu):
            raise RuntimeError(f"Unexpected Docker allocation for {name}")
        if controller and config["Cmd"] != command:
            raise RuntimeError("Unexpected controller entrypoint")
        if phase == "before_workload":
            if not actual["running"]:
                raise RuntimeError(f"{name} is stopped")
            pid = record["State"]["Pid"]
            group = Path(f"/proc/{pid}/cgroup").read_text().strip().removeprefix("0::/")
            cgroup = Path("/sys/fs/cgroup") / group
            actual["cgroup"] = {key: (cgroup / key).read_text().strip() for key in
                                ("cpuset.cpus.effective", "cpu.max", "memory.max", "memory.swap.max")}
            write(run / f"allocation_{phase}.json", allocation)
            if actual["cgroup"] != {"cpuset.cpus.effective": cpus, "memory.max": str(memory),
                                    "memory.swap.max": "0", "cpu.max": f"{quota} {period}" if controller else "max 100000"}:
                raise RuntimeError(f"Unexpected cgroup allocation for {name}")
    return actual_profile


def measure(run, env_name, pps, manifest, protocol):
    raw = [run / name for name in RAW_FILES] + sorted((run / "pcap").glob("post_collector_*.pcap"))
    if len(raw) == len(RAW_FILES) or any(not path.is_file() for path in raw):
        raise RuntimeError("Missing measurement artifacts")
    metadata = read(run / "meta.json")
    interval = protocol["icmp_sources"] / pps if pps else 1
    expected = {"count": protocol["requests_per_run"], "case": "one", "sat_mode": "paced",
                "sat_interval": interval, "sat_payload": protocol["icmp_payload_bytes"],
                "saturators": protocol["icmp_sources"] if pps else 0,
                "delay": "150ms", "capture_snaplen": 0, "capture_drain_s": 2.0}
    for key, value in expected.items():
        if metadata[key] != value:
            raise RuntimeError(f"Workload configuration drift in {key}")
    flow, = audit_run(run)
    metrics = run_metrics(run, run.parent, [flow])
    if metrics["clock_step_abs_max_ms"] > protocol["max_clock_step_ms"]:
        raise RuntimeError("Host clock stepped during measurement")
    if pps and (metrics["generator_reports"] != protocol["icmp_sources"]
                or metrics["generator_rate_fraction"] < protocol["minimum_offered_load_fraction"]):
        raise RuntimeError("Measured offered ICMP rate failed the generator guard")
    with (run / "rtt_a1.csv").open() as file:
        sent = [row for row in csv.DictReader(file) if int(row["i"]) > 0]
    with (run / "controller/samples.csv").open() as file:
        samples = list(csv.DictReader(file))
    if not samples:
        raise RuntimeError("No controller samples")
    if sent:
        start, end = float(sent[0]["t_send"]), float(sent[-1]["t_send"])
        samples = [row for row in samples if start <= float(row["t"]) <= end] or samples
    quota_fraction = manifest["quota_us"] / protocol["cfs_period_us"]
    resource = pd.DataFrame(samples).astype(float)
    sample_intervals = resource.t.diff().fillna(0)
    cpu = resource[["proc_cpu_pct", "cg_cpu_pct"]]
    cpu_mean = cpu.mul(sample_intervals, axis=0).sum() / sample_intervals.sum() if len(cpu) > 1 else cpu.iloc[0]
    result = {
        "env": env_name, "rep": metrics["rep"], "run": run.name,
        "rtt_mean_ms": flow["rtt_mean"], "rtt_p99_ms": flow["rtt_p99"], "rtt_max_ms": flow["rtt_max"],
        "rtt_near_trigger_deviation_ms": flow["rtt_nominal_attack_deviation"],
        "ryu_rss_peak_mib": float(resource.proc_rss_mb.max()),
        "ryu_cpu_pct_one_host_core": float(cpu_mean.proc_cpu_pct),
        "ryu_cpu_pct_of_quota": float(cpu_mean.proc_cpu_pct / quota_fraction),
        "controller_cgroup_peak_mib": float(resource.cg_mem_mb.max()),
        "controller_cgroup_cpu_pct_of_quota": float(cpu_mean.cg_cpu_pct / quota_fraction),
        "actual_icmp_request_pps": metrics["actual_icmp_request_pps"],
        "correct_replies": flow["correct_reply_count"], "missing_capture_requests": len(flow["pcap_missing_sent_ids"]),
        "missing_ids_requests": len(flow["ids_missing_sent_ids"]),
        "daq_dropped": metrics["daq_dropped"], "rst_seen": flow["rst_seen"],
        "server_repeated_start_seq": flow["server_repeated_start_seq"], "trigger_at_100": flow["alert_request_ids"] == [[100]],
        "redirected": flow["handover_ports"] == [2], "all_replies": flow["correct_reply_count"] == protocol["requests_per_run"],
        "no_rst": flow["rst_seen"] == 0,
    }
    write(run / "integrity_run.json", flow)
    write(run / "admitted.json", {"metrics": result, "raw_sha256": digests(raw)})
    return result


def run_campaign(root, quota, pilot_root=None, pilot_rates=None, *, full_once=False, full_campaign=False):
    protocol, limits = read(PROTOCOL_PATH), read(LIMITS_PATH)
    full = full_once or full_campaign
    pilot = pilot_root is None and not full
    guard = protocol["housekeeping_guard"]
    period = protocol["cfs_period_us"]
    images = read(IMAGE_PATH)["images"]
    env = environment("full" if full else "baseline", "one")
    command = FULL_COMMAND if full else COMMAND
    env.update(COMPOSE_FILE=f'{env["COMPOSE_FILE"]}:{HERE / "compose.yaml"}', IDS_RULES=RULES,
               CONTROLLER_CPU_PERIOD=str(period), CONTROLLER_CPU_QUOTA=str(quota), CONTROLLER_MEM="4g")
    sources = [PROTOCOL_PATH, LIMITS_PATH, IMAGE_PATH, POLICY_PATH, Path(__file__).resolve(),
               *(Path(p) for p in env["COMPOSE_FILE"].split(":")), HERE / "snort.rules",
               ROOT / env["RCD_CONFIG"], ROOT / "experiments/exp1/host_policy.py",
               ROOT / "experiments/cpu_lock.py", ROOT / "experiments/exp1/study.py", ROOT / "experiments/exp2/run.py",
               ROOT / "scripts/exp1_kaggle_budget.py", ROOT / "ids/run.sh", ROOT / "lab/exp1.py",
               *(ROOT / "rcd/netexp" / name for name in ("run_exp1.py", "measurement_guard.py", "latency_client.py",
                 "icmp_paced.py", "echo_server.py", "analyze_exp1_integrity.py", "snort_stats.py", "aggregate.py"))]
    if full:
        sources.extend(ROOT / "controller/rcd_controller" / name for name in ("app.py", "tcpstate.py"))
    else:
        author = prepare()
        sources.extend([ROOT / "experiments/exp1/baseline/author_source_manifest.json",
                        ROOT / "experiments/exp1/baseline/author_baseline.py",
                        *(author / name for name in ("tcp_util.py", "tcp_redirection.py",
                                                     "topology.py", "client.py", "server.py"))])
    manifest = {"platform": boot_profile(), "images": images, "source_sha256": digests(sources), "quota_us": quota}
    if full:
        manifest.update(arm="full", included_in_official_n=False)
        rate = 40
    elif pilot:
        rates = sorted(set(pilot_rates or protocol["pilot_aggregate_request_pps"]))
        if not 0 < rates[0] <= rates[-1] < REQUEST_PPS:
            raise ValueError("Exp4 pilot loads must be positive and below the Exp1 offered load")
        plan = [(1, "nosat", 0)] + [(i, "sat", rate) for i, rate in enumerate(rates, 1)]
    else:
        selection = read(pilot_root / "selection.json")
        pilot_manifest = read(pilot_root / "manifest.json")
        if any(pilot_manifest[key] != val for key, val in manifest.items()):
            raise RuntimeError("Pilot and campaign differ in source, platform, image or quota")
        rate = selection["selected_icmp_request_pps"]
        manifest["pilot_root"] = str(pilot_root.relative_to(ROOT))
        manifest["cpu_lock"] = pilot_manifest["cpu_lock"]

    if full_once:
        plan = [(1, "sat", rate)]
    elif not pilot:
        plan = [(rep, name, pps) for rep in range(1, protocol["repetitions_per_condition"] + 1)
                for name, pps in ((("nosat", 0), ("sat", rate)) if rep % 2 else (("sat", rate), ("nosat", 0)))]

    manifest_file = root / "manifest.json"
    planned = {**manifest, "plan": [list(entry) for entry in plan], "protocol": protocol, "thermal_guard": limits}
    if root.exists():
        existing = read(manifest_file)
        if full_campaign and "cpu_lock" in existing:
            planned["cpu_lock"] = existing["cpu_lock"]
        if full_once or pilot or existing != planned:
            raise RuntimeError("Existing cohort has a different frozen configuration")
    else:
        root.mkdir(parents=True)
        write(manifest_file, planned)
    verify_host_policy(root, "campaign_start")
    config = json.loads(sh("docker compose config --format json", env).stdout)
    if not config["networks"]["ctrl"]["internal"]:
        raise RuntimeError("Exp4 requires an internal control network")
    write(root / "resolved_stack.json", {"network": config["networks"]["ctrl"],
          "services": {name: config["services"][name] for name in ("lab", "controller", "ids")}})
    for path in sources:
        dest = root / "source" / path.relative_to(ROOT)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, dest)
    if sh("docker ps --filter name=^rcd- --format '{{.Names}}'").stdout.strip():
        raise RuntimeError("Existing RCD stack is active")
    sensor = cpu_package_temperature_sensor()
    if sensor is None:
        raise RuntimeError("CPU package temperature sensor unavailable")
    monitor_profile = planned.get("cpu_lock")

    def verify_before(run):
        nonlocal monitor_profile
        monitor_profile = verify_stack(run, "before_workload", monitor_profile, images, quota, period, command=command)
        if pilot or full:
            write(root / "manifest.json", {**read(root / "manifest.json"), "cpu_lock": monitor_profile})
        if digests(sources) != manifest["source_sha256"] or boot_profile() != manifest["platform"]:
            raise RuntimeError("Source, kernel or boot changed")

    rows = []
    try:
        for rep, name, pps in plan:
            run = root / f"one_{name}_r{rep}"
            if (run / "admitted.json").exists():
                admitted = read(run / "admitted.json")
                paths = [ROOT / path for path in admitted["raw_sha256"]]
                if not paths or any(path.parent != run and run not in path.parents for path in paths):
                    raise RuntimeError(f"Invalid raw paths for {run}")
                if digests(paths) != admitted["raw_sha256"]:
                    raise RuntimeError(f"Raw data drift in {run}")
                rows.append(admitted["metrics"])
                continue
            if run.exists():
                exclude_attempt(run, "interrupted_before_admission")
            print(f"EXP4_START {name} r{rep} {pps} ICMP requests/s", flush=True)
            for _ in range(1 if full_once else limits["max_attempts_per_block"]):
                if not (wait_until_cool(sensor, limits, root / "thermal_admission.json")
                        and wait_until_quiet(guard, root / "housekeeping_admission.json")):
                    raise RuntimeError("Host admission timed out")
                run_one("one", name, rep, protocol["requests_per_run"], protocol["icmp_sources"],
                        protocol["icmp_sources"] / pps if pps else 1, root, extra_env=env,
                        sat_mode="paced", sat_payload=protocol["icmp_payload_bytes"],
                        capture_drain_s=2.0, capture_snaplen=0, preflight=verify_before,
                        temperature_limit_c=limits["max_cpu_package_c"])
                if not (run / "outcome.json").exists() or not read(run / "outcome.json")["completed"]:
                    raise RuntimeError(f"Incomplete workload or startup guard violation at {run}")
                for admission in ("thermal_admission.json", "housekeeping_admission.json"):
                    shutil.copyfile(root / admission, run / admission)
                for service in ("controller", "ids"):
                    log = sh(f"docker logs rcd-{service}")
                    (run / f"{service}_stdout.txt").write_text(log.stdout + log.stderr)
                verify_stack(run, "after_workload", monitor_profile, images, quota, period, command=command)
                if digests(sources) != manifest["source_sha256"] or boot_profile() != manifest["platform"]:
                    raise RuntimeError("Source, kernel or boot changed")
                if housekeeping_load(run, guard)["within_limit"]:
                    break
                if full_once:
                    raise RuntimeError(f"Housekeeping load exceeded its limit at {run}")
                attempt = exclude_attempt(run, "housekeeping_cpu_guard")
                print(f"EXP4_EXCLUDED {run.name} attempt {attempt}: housekeeping CPU", flush=True)
            else:
                raise RuntimeError(f"Housekeeping load exceeded its limit at {run}")
            result = measure(run, name, pps, manifest, protocol)
            rows.append(result)
            pd.DataFrame(rows).to_csv(root / "rounds.csv", index=False)
            print(f"EXP4_MEASURED {json.dumps(result)}", flush=True)
            if not pilot:
                continue
            works = result["all_replies"] and result["redirected"] and result["trigger_at_100"]
            saturated = result["controller_cgroup_cpu_pct_of_quota"] >= 100 * protocol["pilot_min_quota_use_fraction"]
            if name == "nosat" and (not works or saturated):
                raise RuntimeError("Normal pilot did not establish an unsaturated functioning baseline")
            if name == "sat" and works and saturated:
                write(root / "selection.json", {"selected_icmp_request_pps": pps, "run": run.name,
                      "rule": "Lowest tested load with >=90% quota use, 120 correct replies and scheduled redirection"})
                break
    except Exception as error:
        write(root / "failure.json", {"reason": str(error), "admitted_runs": len(rows), "time": time.time()})
        raise
    finally:
        sh("docker compose stop controller ids lab", env)

    if full_once:
        print("EXP4_FULL_TRIAL_COMPLETE", flush=True)
        return
    if pilot:
        if not (root / "selection.json").exists():
            raise RuntimeError("No pilot load met saturation and functional criteria")
        print("EXP4_PILOT_COMPLETE", flush=True)
        return
    df = pd.DataFrame(rows)
    if df.groupby("env")["rep"].nunique().to_dict() != dict.fromkeys(("nosat", "sat"), protocol["repetitions_per_condition"]):
        raise RuntimeError("Exp4 repetition count mismatch")
    metrics = [c for c in df.columns if c not in ("env", "rep", "run", "trigger_at_100", "redirected", "all_replies", "no_rst")]
    aggregate(df, root, ["env"], metrics, ["trigger_at_100", "redirected", "all_replies", "no_rst"])
    write(root / "audit.json", {"status": "PASS", "repetitions_per_condition": df.groupby("env").size().to_dict(),
          "stack_stopped": True, "imported_trial_runs": 0})
    print("EXP4_FULL_CAMPAIGN_COMPLETE" if full_campaign else "EXP4_BASELINE_COMPLETE", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--pilot-quota-us", type=int)
    mode.add_argument("--pilot-root", type=Path)
    mode.add_argument("--full-once", action="store_true", help="Run one Full trial at 1300 µs quota and 40 ICMP requests/s")
    mode.add_argument("--full-campaign", action="store_true", help="Run Full with 20 trials at each baseline load")
    parser.add_argument("--pilot-rates", type=int, nargs="+", help="Override the trial ICMP rate grid")
    args = parser.parse_args()
    pilot = args.pilot_root.resolve() if args.pilot_root else None
    full = args.full_once or args.full_campaign
    if (pilot or full) and args.pilot_rates:
        parser.error("--pilot-rates requires --pilot-quota-us")
    root = args.out.resolve()
    if ROOT / f"results/{'official' if pilot else 'trial'}/exp4" not in root.parents:
        parser.error("use a fresh results/{official,trial}/exp4/ directory for this stage")
    quota = 1300 if full else read(pilot / "manifest.json")["quota_us"] if pilot else args.pilot_quota_us
    if not 1000 <= quota <= read(PROTOCOL_PATH)["cfs_period_us"]:
        parser.error("quota must be 1000 µs or greater, within the CFS period")
    run_campaign(root, quota, pilot, args.pilot_rates, full_once=args.full_once, full_campaign=args.full_campaign)


if __name__ == "__main__":
    main()
