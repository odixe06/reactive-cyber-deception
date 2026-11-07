"""Run Exp1 cases (paper §4.2.2) with a fresh controller and IDS per run.

    python -m rcd.netexp.run_exp1 --cases one two seq --env nosat sat --reps 1
Manual runs land in results/trial/exp1/manual/<case>_<env>_r<k>/ (client RTT CSVs, server logs, controller
events/samples, Snort post-collector PCAP, meta.json). A run with meta.json is complete and skipped, so
rerunning the same command resumes a campaign; a failed run leaves error.txt and the campaign goes on.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import threading
import time
from pathlib import Path

import psutil
from rcd.netexp.measurement_guard import check_temperature

ROOT = Path(__file__).resolve().parents[2]


def sh(cmd: str, env: dict | None = None, check: bool = True, timeout: float | None = None) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(cmd, shell=True, cwd=ROOT, env={**os.environ, **(env or {})}, check=check,
                              capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as e:
        out = (e.stdout or b"").decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
        return subprocess.CompletedProcess(cmd, 124, out, f"timeout after {timeout} s")


def fresh_run_dir(run: Path) -> bool:
    """False when the run is already complete (resume); otherwise an empty run directory exists."""
    if (run / "meta.json").exists():
        print(f"{run.name}: done, skipped", flush=True)
        return False
    if run.exists():
        try:
            shutil.rmtree(run)
        except PermissionError:  # files a crashed run left as root
            sh(f"docker exec rcd-lab rm -rf /work/{run.relative_to(ROOT)}", check=False)
    (run / "controller").mkdir(parents=True)
    (run / "pcap").mkdir()
    return True


def start_stack(run: Path, env: dict, services: str = "lab controller ids") -> bool:
    sh("docker compose rm -sf controller ids", env, check=False)
    up = sh(f"docker compose up -d --no-build {services}", env, check=False)
    if up.returncode:
        (run / "error.txt").write_text(up.stdout + up.stderr)
        print(f"{run.name}: compose failed, see error.txt", flush=True)
        return False
    time.sleep(4)
    return True


def cpu_package_temperature_sensor():
    """Resolve a labelled CPU package sensor; thermal_zone numbering can change."""
    for device in sorted(Path("/sys/class/hwmon").glob("hwmon*")):
        if (device / "name").read_text().strip() == "coretemp":
            for label in sorted(device.glob("temp*_label")):
                if label.read_text().strip() == "Package id 0":
                    return label.with_name(label.name.replace("_label", "_input"))
    for zone in sorted(Path("/sys/class/thermal").glob("thermal_zone*")):
        if (zone / "type").read_text().strip() == "x86_pkg_temp":
            return zone / "temp"
    return None


class HostMonitor(threading.Thread):
    """Whole-machine CPU/RAM (the paper's controller ran on the same host as Mininet)."""

    def __init__(self, out: Path, period: float = 0.2, temperature_limit_c=None):
        super().__init__(daemon=True)
        self.out, self.period, self.stop = out, period, threading.Event()
        self.temperature_limit_c = temperature_limit_c
        thermal = Path("/sys/devices/system/cpu/cpu2/thermal_throttle")
        self.platform_paths = {
            "cpu_package_temp_millideg": cpu_package_temperature_sensor(),
            "cpu2_freq_khz": Path("/sys/devices/system/cpu/cpu2/cpufreq/scaling_cur_freq"),
            **{name: thermal / name for name in ("core_throttle_count", "core_throttle_total_time_ms",
                                                "package_throttle_count", "package_throttle_total_time_ms")},
        }

    def run(self):
        psutil.cpu_percent()
        psutil.cpu_percent(percpu=True)
        self.out.with_name("host_monitor_sources.json").write_text(json.dumps(
            {key: str(path) if path is not None else None for key, path in self.platform_paths.items()}, indent=2) + "\n")
        with self.out.open("w") as fh:
            fh.write("t,host_cpu_pct,host_mem_used_mb,monotonic_s,monotonic_raw_s,housekeeping_cpu_pct,host_mem_available_mb,swap_out_bytes,"
                     + ",".join(self.platform_paths) + "\n")
            while not self.stop.wait(self.period):
                realtime, monotonic, raw = time.time(), time.monotonic(), time.clock_gettime(time.CLOCK_MONOTONIC_RAW)
                vm = psutil.virtual_memory()
                per_cpu = psutil.cpu_percent(percpu=True)
                housekeeping = [value for cpu, value in enumerate(per_cpu) if cpu not in range(2, 8)]
                telemetry = [path.read_text().strip() if path is not None and path.exists() else ""
                             for path in self.platform_paths.values()]
                fh.write(f"{realtime:.6f},{psutil.cpu_percent():.1f},{(vm.total - vm.available) / 2**20:.0f},"
                         f"{monotonic:.6f},{raw:.6f},{sum(housekeeping)/len(housekeeping):.1f},"
                         f"{vm.available / 2**20:.0f},{psutil.swap_memory().sout}," + ",".join(telemetry) + "\n")
                fh.flush()
                if self.temperature_limit_c is not None and check_temperature(
                        self.out.parent, self.platform_paths["cpu_package_temp_millideg"],
                        self.temperature_limit_c, "workload"):
                    # Kill the isolated lab, including generators and namespace processes.
                    # Merely killing docker-exec would leave the measured workload running.
                    subprocess.run(["docker", "kill", "rcd-lab"], capture_output=True, timeout=10, check=True)
                    return


def record_outcome(run: Path, returncode: int, invocation: dict, timed_out: bool | None = None) -> dict:
    """Keep timed-out workloads in the planned denominator, without claiming completion."""
    if timed_out is None:
        timed_out = returncode == 124
    if timed_out and not (run / "meta.json").exists() and any(run.glob("rtt_*.csv")):
        metadata = {**invocation, "completed": False, "finished": None,
                    "metadata_origin": "timeout_recovery"}
        (run / "meta.json").write_text(json.dumps(metadata, indent=2) + "\n")
    outcome = {"returncode": returncode, "timed_out": timed_out,
               "completed": returncode == 0 and (run / "meta.json").exists() and not (run / "environment_invalid.json").exists(),
               "timeout_seconds": 1200, "recorded_at": time.time()}
    if (run / "environment_invalid.json").exists():
        outcome["invalid_environment"] = True
    (run / "outcome.json").write_text(json.dumps(outcome, indent=2) + "\n")
    return outcome


def run_one(case: str, env_name: str, rep: int, count: int, saturators: int, sat_interval: float,
            out_root: Path, extra_env: dict | None = None, tag: str = "", sat_mode: str = "closed",
            sat_preload: int = 25, icmp_fastpath: bool = False, capture_drain_s: float = 0.0,
            sat_payload: int = 0, echo_lines: bool = False, capture_snaplen: int = 128,
            preflight=None, temperature_limit_c=None) -> Path:
    run = out_root / f"{case}_{env_name}{tag}_r{rep}"
    if not fresh_run_dir(run):
        return run
    env = {"RUN_DIR": f"./{run.relative_to(ROOT)}", "RCD_CONFIG": "experiments/exp1/legacy/exp1_seq.yaml" if case == "seq" else "experiments/exp1/legacy/exp1.yaml",
           **(extra_env or {})}
    if not start_stack(run, env):
        return run
    sats = saturators if env_name == "sat" else 0
    invocation = {"case": case, "count": count, "saturators": sats,
                  "sat_interval": sat_interval, "sat_mode": sat_mode, "sat_preload": sat_preload,
                  "sat_payload": sat_payload, "icmp_fastpath": icmp_fastpath,
                  "capture_drain_s": capture_drain_s, "capture_snaplen": capture_snaplen,
                  "workload": "echo_lines" if echo_lines else "paper",
                  "attackers": ["a1", "a2"] if case == "two" else ["a1"]}
    (run / "invocation.json").write_text(json.dumps(invocation, indent=2) + "\n")
    if preflight is not None:
        try:
            preflight(run)
        except Exception as error:
            (run / "startup_error.txt").write_text(str(error) + "\n")
            record_outcome(run, 1, invocation)
            sh("docker compose stop controller ids", env, check=False)
            return run
    if temperature_limit_c is not None and check_temperature(
            run, cpu_package_temperature_sensor(), temperature_limit_c, "before_workload"):
        record_outcome(run, 1, invocation)
        sh("docker compose stop controller ids", env, check=False)
        return run
    mon = (HostMonitor(run / "host_samples.csv") if temperature_limit_c is None else
           HostMonitor(run / "host_samples.csv", temperature_limit_c=temperature_limit_c))
    mon.start()
    r = sh(f"docker exec rcd-lab timeout --verbose --signal=INT --kill-after=10s 1200s python3 /work/lab/exp1.py --case {case} --count {count} "
           f"--saturators {sats} --sat-interval {sat_interval} --sat-mode {sat_mode} --sat-preload {sat_preload} "
           f"--capture-drain-s {capture_drain_s} "
           f"--sat-payload {sat_payload} "
           f"--capture-snaplen {capture_snaplen} "
           f"{'--echo-lines ' if echo_lines else ''}"
           f"{'--icmp-fastpath ' if icmp_fastpath else ''}--out /work/{run.relative_to(ROOT)}",
           env, check=False, timeout=1230)
    timed_out = r.returncode == 124 or "timeout: sending signal INT to command" in r.stderr
    if timed_out:
        sh("docker exec rcd-lab mn -c", check=False)
    mon.stop.set()
    mon.join(timeout=15 if temperature_limit_c is not None else 2)
    (run / "lab_stdout.txt").write_text(r.stdout + r.stderr)
    sh("docker compose stop controller ids", env, check=False)
    sh(f"docker exec rcd-lab chown -R {os.getuid()}:{os.getgid()} /work/{run.relative_to(ROOT)}", check=False)
    record_outcome(run, r.returncode, invocation, timed_out=timed_out)
    print(f"{run.name}: exit={r.returncode}", flush=True)
    return run


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cases", nargs="+", default=["one", "two", "seq"])
    ap.add_argument("--env", nargs="+", default=["nosat", "sat"])
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--count", type=int, default=250, help="Fig. 4 x-axis: 250 packets")
    ap.add_argument("--saturators", type=int, default=30)
    ap.add_argument("--sat-interval", type=float, default=0.01)
    ap.add_argument("--out", type=Path, default=ROOT / "results/trial/exp1/manual")
    a = ap.parse_args()
    for rep in range(1, a.reps + 1):
        for env_name in a.env:
            for case in a.cases:
                run_one(case, env_name, rep, a.count, a.saturators, a.sat_interval, a.out)


if __name__ == "__main__":
    main()
