"""Trial Exp4 baseline on a Pi-like envelope: Ryu and Snort share CPU2-5 capped at 500 or 600 MHz and 4 GiB.

Prepare the host with `sudo bash experiments/exp4/pi_host.sh apply <MHz>` after the normal lock.
Pilot: --pilot-rates; pairs: --rate and --pairs, with --arms baseline full interleaved per block. Results stay trial.
"""

import argparse
import csv
import json
from pathlib import Path
import shutil
import subprocess
import threading
import time

import pandas as pd

from experiments.cpu_lock import verify_cpu_lock
from experiments.exp1.baseline.prepare_source import prepare
from experiments.exp1.host_policy import capture_policy, load_policy
from experiments.exp1.study import environment
from experiments.exp2.run import housekeeping_load, wait_until_quiet
from experiments.exp4.run import (COMMAND, FULL_COMMAND, HERE, IMAGE_PATH, LIMITS_PATH, PROTOCOL_PATH, RULES, boot_profile,
                                  digests, measure, read, write)
from rcd.netexp.measurement_guard import wait_until_cool
from rcd.netexp.run_exp1 import ROOT, cpu_package_temperature_sensor, run_one, sh
from scripts.exp1_kaggle_budget import verify_budget

PI_CPUS, PI_MEMORY, LAB_CPUS = "2-5", 4 * 2**30, "6-7"
USER_CPU_MAX = "50000 100000"
ENVELOPE = Path("/sys/fs/cgroup/rcd.slice/rcd-pi.slice")
EXPECTED = {"/rcd-controller": (PI_CPUS, "rcd-pi.slice", 4 * 2**30),
            "/rcd-ids": (PI_CPUS, "rcd-pi.slice", 2**30),
            "/rcd-lab": (LAB_CPUS, "rcd.slice", 4 * 2**30)}


def expected_policy(khz):
    policy = load_policy()
    for n in range(2, 6):
        policy["policies"][str(n)]["scaling_max_freq"] = str(khz)
    return policy


def verify_stack(run, phase, profile, khz, command=COMMAND):
    verify_cpu_lock(run, {"rcd.slice", "rcd-pi.slice"})
    actual_profile = read(run / "cpu_lock.json")
    if profile and actual_profile != profile:
        raise RuntimeError("CPU/IRQ partition differs from cohort start")
    policy = capture_policy()
    write(run / f"host_policy_{phase}.json", policy)
    if policy != expected_policy(khz):
        raise RuntimeError("CPU2-5 are not at the Pi frequency ceiling, or host policy drifted")
    verify_budget()
    envelope = {key: (ENVELOPE / key).read_text().strip()
                for key in ("cpuset.cpus.effective", "memory.max", "memory.swap.max")}
    user_cpu_max = Path("/sys/fs/cgroup/user.slice/cpu.max").read_text().strip()
    allocation = {"envelope": envelope, "user_slice_cpu_max": user_cpu_max}
    for record in json.loads(subprocess.check_output(["docker", "inspect", *EXPECTED], text=True)):
        host = record["HostConfig"]
        allocation[record["Name"]] = actual = {
            "cpuset": host["CpusetCpus"], "parent": host["CgroupParent"], "memory": host["Memory"],
            "cpu_quota": host["CpuQuota"], "running": record["State"]["Running"]}
        if (actual["cpuset"], actual["parent"], actual["memory"]) != EXPECTED[record["Name"]] or actual["cpu_quota"]:
            raise RuntimeError(f"Unexpected Docker allocation for {record['Name']}")
        if record["Name"] == "/rcd-controller" and record["Config"]["Cmd"] != command:
            raise RuntimeError("Unexpected controller entrypoint")
        if phase == "before_workload" and not actual["running"]:
            raise RuntimeError(f"{record['Name']} is stopped")
    write(run / f"allocation_{phase}.json", allocation)
    if envelope != {"cpuset.cpus.effective": PI_CPUS, "memory.max": str(PI_MEMORY), "memory.swap.max": "0"}:
        raise RuntimeError("Pi envelope cgroup is not CPU2-5 / 4 GiB / no swap")
    if user_cpu_max != USER_CPU_MAX:
        raise RuntimeError("user.slice CPU cap is not active")
    return actual_profile


class EnvelopeSampler(threading.Thread):
    """Whole-envelope RAM and CPU, and CPU2-5 frequency, every 0.5 s."""

    def __init__(self, path):
        super().__init__(daemon=True)
        self.path, self.stop = path, threading.Event()

    def run(self):
        with self.path.open("w", newline="") as file:
            out = csv.writer(file)
            out.writerow(["t", "mem_current_mib", "anon_mib", "file_mib", "cpu_usage_usec",
                          *(f"cpu{n}_khz" for n in range(2, 6))])
            while not self.stop.is_set():
                try:
                    stat = dict(line.split() for line in (ENVELOPE / "memory.stat").read_text().splitlines())
                    usage = dict(line.split() for line in (ENVELOPE / "cpu.stat").read_text().splitlines())
                    out.writerow([f"{time.time():.6f}", int((ENVELOPE / "memory.current").read_text()) / 2**20,
                                  int(stat["anon"]) / 2**20, int(stat["file"]) / 2**20, usage["usage_usec"],
                                  *(Path(f"/sys/devices/system/cpu/cpu{n}/cpufreq/scaling_cur_freq").read_text().strip()
                                    for n in range(2, 6))])
                    file.flush()
                except FileNotFoundError:
                    pass
                self.stop.wait(0.5)


def exclude_attempt(root, run, reason):
    base = ROOT / "results/trial/exp4/runtime_exclusions" / root.name / run.parent.relative_to(root)
    attempt = len(list(base.glob(f"{run.name}_attempt*"))) + 1
    target = base / f"{run.name}_attempt{attempt:02d}"
    base.mkdir(parents=True, exist_ok=True)
    run.rename(target)
    write(target / "exclusion.json", {"reason": reason, "original_run": str(run.relative_to(ROOT)),
                                     "included_in_official_n": False})
    return attempt


def envelope_metrics(run):
    with (run / "rtt_a1.csv").open() as file:
        sent = [float(row["t_send"]) for row in csv.DictReader(file) if int(row["i"]) > 0]
    frame = pd.read_csv(run / "pi_envelope.csv")
    window = frame[(frame.t >= sent[0]) & (frame.t <= sent[-1])] if sent else frame
    window = window if len(window) > 1 else frame
    span = window.t.iloc[-1] - window.t.iloc[0]
    busy = (window.cpu_usage_usec.iloc[-1] - window.cpu_usage_usec.iloc[0]) / 1e6
    return {"envelope_mem_peak_mib": float(window.mem_current_mib.max()),
            "envelope_anon_peak_mib": float(window.anon_mib.max()),
            "envelope_cpu_pct_of_4cpus": float(100 * busy / span / 4) if span > 0 else float("nan"),
            "pi_cpu_khz_max": int(window[[f"cpu{n}_khz" for n in range(2, 6)]].max().max())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--mhz", type=int, choices=[500, 600], required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--pilot-rates", type=int, nargs="+")
    mode.add_argument("--rate", type=int)
    parser.add_argument("--pairs", type=int, default=3)
    parser.add_argument("--arms", nargs="+", choices=["baseline", "full"], default=["baseline"])
    args = parser.parse_args()
    root = args.out.resolve()
    if ROOT / "results/trial/exp4" not in root.parents or root.exists():
        parser.error("use a fresh results/trial/exp4/ directory")
    protocol, limits, images = read(PROTOCOL_PATH), read(LIMITS_PATH), read(IMAGE_PATH)["images"]
    guard, period = protocol["housekeeping_guard"], 100000
    arms = ["baseline"] if args.pilot_rates else list(dict.fromkeys(args.arms))
    if args.pilot_rates:
        plan = [(1, "nosat", 0, "baseline")] + [(i, "sat", rate, "baseline")
                                                for i, rate in enumerate(sorted(args.pilot_rates), 1)]
    else:
        plan = [(rep, name, pps, arm) for rep in range(1, args.pairs + 1)
                for arm in (arms if rep % 2 else arms[::-1])
                for name, pps in ((("nosat", 0), ("sat", args.rate)) if rep % 2 else (("sat", args.rate), ("nosat", 0)))]
    envs = {}
    for arm in arms:
        envs[arm] = env = environment(arm, "one")
        env.update(COMPOSE_FILE=f'{env["COMPOSE_FILE"]}:{HERE / "compose.yaml"}:{HERE / "compose.pi.yaml"}',
                   IDS_RULES=RULES, CONTROLLER_CPU_PERIOD=str(period), CONTROLLER_CPU_QUOTA="0", CONTROLLER_MEM="4g")
    commands = {"baseline": COMMAND, "full": FULL_COMMAND}
    author = prepare()
    sources = [*(ROOT / envs[arm]["RCD_CONFIG"] for arm in arms),
               *(ROOT / "controller/rcd_controller" / name for name in ("app.py", "tcpstate.py") if "full" in arms),
               PROTOCOL_PATH, LIMITS_PATH, IMAGE_PATH, Path(__file__).resolve(), HERE / "run.py", HERE / "pi_host.sh",
               *dict.fromkeys(Path(p) for arm in arms for p in envs[arm]["COMPOSE_FILE"].split(":")), HERE / "snort.rules",
               ROOT / "experiments/cpu_lock.py", ROOT / "experiments/exp1/baseline/author_baseline.py",
               *(author / name for name in ("tcp_util.py", "tcp_redirection.py")),
               *(ROOT / "rcd/netexp" / name for name in ("run_exp1.py", "analyze_exp1_integrity.py", "icmp_paced.py"))]
    khz = args.mhz * 1000
    manifest = {"profile": {"pi_cpus": PI_CPUS, "pi_max_khz": khz, "user_slice_cpu_max": USER_CPU_MAX, "pi_memory_bytes": PI_MEMORY,
                            "envelope": "Ryu + Snort", "lab_cpus": LAB_CPUS, "cpu_quota": "none"},
                "platform": boot_profile(), "images": images, "source_sha256": digests(sources),
                "plan": [list(entry) for entry in plan], "included_in_official_n": False}
    root.mkdir(parents=True)
    write(root / "manifest.json", manifest)
    for path in sources:
        dest = root / "source" / path.relative_to(ROOT)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, dest)
    if sh("docker ps --filter name=^rcd- --format '{{.Names}}'").stdout.strip():
        raise RuntimeError("Existing RCD stack is active")
    sensor = cpu_package_temperature_sensor()
    profile, arm = None, arms[0]

    def verify_before(run):
        nonlocal profile
        profile = verify_stack(run, "before_workload", profile, khz, commands[arm])

    rows = []
    try:
        for rep, name, pps, arm in plan:
            env, out = envs[arm], (root / arm if len(arms) > 1 else root)
            run = out / f"one_{name}_r{rep}"
            print(f"EXP4PI_START {arm} {name} r{rep} {pps} ICMP requests/s", flush=True)
            for _ in range(limits["max_attempts_per_block"]):
                if not (wait_until_cool(sensor, limits, root / "thermal_admission.json")
                        and wait_until_quiet(guard, root / "housekeeping_admission.json")):
                    raise RuntimeError("Host admission timed out")
                sampler = EnvelopeSampler(root / "pi_envelope.partial.csv")
                sampler.start()
                try:
                    run_one("one", name, rep, protocol["requests_per_run"], protocol["icmp_sources"],
                            protocol["icmp_sources"] / pps if pps else 1, out, extra_env=env,
                            sat_mode="paced", sat_payload=protocol["icmp_payload_bytes"],
                            capture_drain_s=2.0, capture_snaplen=0, preflight=verify_before,
                            temperature_limit_c=limits["max_cpu_package_c"])
                finally:
                    sampler.stop.set()
                    sampler.join()
                if run.exists():
                    shutil.move(root / "pi_envelope.partial.csv", run / "pi_envelope.csv")
                if not (run / "outcome.json").exists() or not read(run / "outcome.json")["completed"]:
                    raise RuntimeError(f"Incomplete workload or startup guard violation at {run}")
                for service in ("controller", "ids"):
                    log = sh(f"docker logs rcd-{service}")
                    (run / f"{service}_stdout.txt").write_text(log.stdout + log.stderr)
                verify_stack(run, "after_workload", profile, khz, commands[arm])
                if digests(sources) != manifest["source_sha256"] or boot_profile() != manifest["platform"]:
                    raise RuntimeError("Source, kernel or boot changed")
                if housekeeping_load(run, guard)["within_limit"]:
                    break
                attempt = exclude_attempt(root, run, "housekeeping_cpu_guard")
                print(f"EXP4PI_EXCLUDED {run.name} attempt {attempt}: housekeeping CPU", flush=True)
            else:
                raise RuntimeError(f"Housekeeping load exceeded its limit at {run}")
            # quota_us = period: "% of quota" fields read as % of one capped core.
            result = {**measure(run, name, pps, {"quota_us": protocol["cfs_period_us"]}, protocol),
                      **envelope_metrics(run), "arm": arm}
            if result["pi_cpu_khz_max"] > khz + 5000:
                raise RuntimeError(f"CPU2-5 exceeded the Pi frequency ceiling during {run.name}")
            admitted = read(run / "admitted.json")
            admitted["metrics"] = result
            admitted["raw_sha256"].update(digests([run / "pi_envelope.csv"]))
            write(run / "admitted.json", admitted)
            rows.append(result)
            pd.DataFrame(rows).to_csv(root / "rounds.csv", index=False)
            print(f"EXP4PI_MEASURED {json.dumps(result)}", flush=True)
            if args.pilot_rates and name == "sat" and result["all_replies"] and result["redirected"] \
                    and result["trigger_at_100"] and result["ryu_cpu_pct_of_quota"] >= 90:
                write(root / "selection.json", {"selected_icmp_request_pps": pps, "run": run.name,
                      "rule": "Lowest tested load with Ryu >=90% of one capped core, 120 replies, redirection at 100"})
                break
    except Exception as error:
        write(root / "failure.json", {"reason": str(error), "admitted_runs": len(rows), "time": time.time()})
        raise
    finally:
        sh("docker compose stop controller ids lab", env)
    print("EXP4PI_COMPLETE", flush=True)


if __name__ == "__main__":
    main()
