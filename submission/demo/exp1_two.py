"""Run one Exp1 Full two/nosat take with the existing Mininet echo workload."""

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LAB_PYTHON = Path("/home/odixe/Tools/miniconda3/envs/rcd/bin/python")
if not LAB_PYTHON.is_file():
    LAB_PYTHON = Path(sys.executable)

CONTAINERS = ("rcd-controller", "rcd-ids", "rcd-lab")
COMMAND = ["ryu-manager", "--default-log-level", "30", "--ofp-tcp-listen-port", "6653", "rcd_controller.app"]


LATEST = ROOT / "submission/demo/runs/exp1_two_latest"
VIEWS = {
    "events": ("controller/events.csv",),
    "backends": ("victim.csv", "honey.csv"),
    "rtt": ("rtt_a1.csv", "rtt_a2.csv"),
}
EVENTS = {"event", "alert", "handover_start", "handover_done", "handover_failed"}
SOURCES = ("10.0.0.3:", "10.0.0.4:")


def create_take(latest, prefix, run_name):
    latest.parent.mkdir(parents=True, exist_ok=True)
    take = Path(tempfile.mkdtemp(prefix=prefix, dir=latest.parent))
    target = (take / run_name).relative_to(ROOT)
    pointer = take / "latest.tmp"
    pointer.write_text(f"{target}\n")
    pointer.replace(latest)
    print(f"Take: {target}", flush=True)
    return take


def show_log(view):
    if not LATEST.is_file():
        print("Đang chờ terminal 1 tạo take.", flush=True)
        while not LATEST.is_file():
            time.sleep(1)
    run = ROOT / LATEST.read_text().strip()
    print(f"Take: {run.relative_to(ROOT)}", flush=True)
    lines = "3" if view == "rtt" else "+1"
    headers = "-q" if view == "events" else "-v"
    command = ["tail", headers, "-n", lines, "-F", *(str(run / name) for name in VIEWS[view])]
    tail = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    backend = ""
    try:
        for line in tail.stdout:
            if view == "rtt":
                print(line, end="", flush=True)
                continue
            if line.startswith("==> "):
                backend = Path(line.removeprefix("==> ").removesuffix(" <==\n")).stem
                continue
            fields = line.rstrip("\n").split(",", 2)
            if len(fields) != 3:
                continue
            _, field, detail = fields
            if view == "events" and field in EVENTS:
                print(line, end="", flush=True)
            elif view == "backends" and field.startswith(SOURCES):
                print(backend, field, detail, flush=True)
    except KeyboardInterrupt:
        pass
    finally:
        if tail.poll() is None:
            tail.terminate()
        tail.wait()
        tail.stdout.close()


def run_take():
    from experiments.cpu_lock import verify_cpu_lock
    from experiments.exp1.host_policy import verify_host_policy
    from experiments.exp1.resources import verify_allocation
    from experiments.exp1.run import locked_startup, verify_resource_profile
    from experiments.exp1.study import environment
    from rcd.netexp.analyze_exp1_integrity import audit_run
    from rcd.netexp.measurement_guard import wait_until_cool
    from rcd.netexp.run_exp1 import cpu_package_temperature_sensor, run_one

    running = subprocess.check_output(["docker", "ps", "--format", "{{.Names}}"], text=True)
    if set(running.splitlines()).intersection(CONTAINERS):
        raise SystemExit("Stack RCD đang chạy. Kiểm tra job sở hữu stack trước khi quay.")

    images = json.loads((ROOT / "experiments/exp1/image_manifest.json").read_text())["images"]
    limits = json.loads((ROOT / "experiments/measurement_limits.json").read_text())
    take = create_take(LATEST, "exp1_two_", "two_nosat_r1")
    print("Đang chờ guard nhiệt trước khi khởi động lab.", flush=True)
    if not wait_until_cool(cpu_package_temperature_sensor(), limits, take / "runtime_wait.json"):
        raise SystemExit(f"Guard nhiệt chưa đạt. Xem {take / 'runtime_wait.json'}.")

    def preflight(run):
        locked_startup(run, images, COMMAND)
        profile = json.loads((run / "cpu_lock.json").read_text())
        if profile["cpu_partition"] != "root":
            raise RuntimeError("Exp1 Full yêu cầu CPU partition root.")
        verify_resource_profile(run, profile, "before_workload")

    try:
        run = run_one("two", "nosat", 1, count=250, saturators=0, sat_interval=0,
                      out_root=take, extra_env=environment("full", "two"),
                      capture_drain_s=2.0, capture_snaplen=0, preflight=preflight,
                      temperature_limit_c=limits["max_cpu_package_c"])
        outcome = run / "outcome.json"
        if not outcome.exists() or not json.loads(outcome.read_text())["completed"]:
            raise SystemExit(f"Lượt đo chưa hoàn tất. Xem log trong {run}.")
        verify_host_policy(run, "after_workload")
        verify_allocation(run, images)
        verify_cpu_lock(run)
        flows = audit_run(run)
        (run / "integrity_run.json").write_text(json.dumps(flows, indent=2) + "\n")
        print("Flow  Reply        Cổng handover  Request tại victim/honey  RTT p99 (ms)")
        for flow in flows:
            ids = flow["endpoint_request_ids"]
            replies = f"{flow['correct_reply_count']}/{flow['expected']}"
            backend_counts = f"{len(ids['victim'])}/{len(ids['honey'])}"
            print(f"{flow['attacker']:5} {replies:12} {str(flow['handover_ports']):14} "
                  f"{backend_counts:26} {flow['rtt_p99']}")
        if {flow["attacker"] for flow in flows} != {"a1", "a2"} or any(
            flow["handover_ports"] != [2] or not flow["endpoint_request_ids"]["honey"]
            for flow in flows
        ):
            raise SystemExit(f"Chưa xác nhận cả hai flow chuyển sang honey. Xem {run / 'integrity_run.json'}.")
    finally:
        cleanup = subprocess.run(["docker", "stop", *CONTAINERS], capture_output=True, text=True)
        if cleanup.returncode:
            print(cleanup.stderr.strip(), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("run", *VIEWS), nargs="?", default="run")
    mode = parser.parse_args().mode
    if mode == "run":
        if Path(sys.executable).resolve() != LAB_PYTHON.resolve():
            os.execv(LAB_PYTHON, [str(LAB_PYTHON), "-B", "-u", "-m", "demo.exp1_two", "run"])
        run_take()
    else:
        show_log(mode)
