"""Record one Exp1 B1 SSH-in-TLS take and follow its evidence."""

import argparse
import csv
import json
import os
import subprocess
import sys
import time

from submission.demo.exp1_two import CONTAINERS, LAB_PYTHON, ROOT, create_take

LATEST = ROOT / "submission/demo/runs/exp1_encrypted_latest"
SECONDS = 60
VIEWS = {
    "events": ("controller/events.csv",),
    "criu": ("migrate.json",),
    "session": ("client.log", "summary.json"),
}
EVENTS = {"event", "alert", "handover_start", "handover_done", "handover_failed"}


def show_log(mode):
    if not LATEST.is_file():
        print("Đang chờ terminal 1 tạo take.", flush=True)
        while not LATEST.is_file():
            time.sleep(1)
    run = ROOT / LATEST.read_text().strip()
    print(f"Take: {run.relative_to(ROOT)}", flush=True)
    command = ["tail", "-n", "+1", "-F", *(str(run / name) for name in VIEWS[mode])]
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True) as tail:
        try:
            for line in tail.stdout:
                if mode == "events":
                    fields = line.split(",", 2)
                    if len(fields) < 3 or fields[1] not in EVENTS:
                        continue
                print(line, end="", flush=True)
        except KeyboardInterrupt:
            pass
        finally:
            if tail.poll() is None:
                tail.terminate()


def run_take():
    from experiments.exp1.host_policy import verify_host_policy
    from experiments.exp1_spe.run import pin_orchestration, run_one
    from rcd.netexp.analyze_exp1_tls import analyse
    from rcd.netexp.measurement_guard import wait_until_cool
    from rcd.netexp.run_exp1 import cpu_package_temperature_sensor

    running = subprocess.check_output(["docker", "ps", "--format", "{{.Names}}"], text=True)
    if set(running.splitlines()).intersection(CONTAINERS):
        raise SystemExit("Stack RCD đang chạy. Kiểm tra job sở hữu stack trước khi quay.")

    take = create_take(LATEST, "exp1_encrypted_", "ssh_r1")
    verify_host_policy(take, "before_workload")
    limits = json.loads((ROOT / "experiments/measurement_limits.json").read_text())
    print("Đang chờ guard nhiệt trước khi khởi động lab.", flush=True)
    if not wait_until_cool(cpu_package_temperature_sensor(), limits, take / "runtime_wait.json"):
        raise SystemExit(f"Guard nhiệt chưa đạt. Xem {take / 'runtime_wait.json'}.")
    pin_orchestration()

    try:
        run = run_one("ssh", 1, SECONDS, take, duplex_rate=True)
        if not (run / "meta.json").is_file():
            raise SystemExit(f"Lượt đo chưa hoàn tất. Xem error.txt hoặc lab_stdout.txt tại {run}.")
        result = analyse(run, take / "control")
        migration_log = run / "migrate.json"
        transfer = json.loads(migration_log.read_text().splitlines()[0]) if migration_log.is_file() else {}
        with (run / "controller/events.csv").open() as events:
            ports = [json.loads(event["detail"]).get("port") for event in csv.DictReader(events)
                     if event["event"] == "handover_done"]
        summary = {
            "criu_ok": transfer.get("ok"),
            "handover_ports": ports,
            "session_continues": result["session_continues"],
            "session_after_redirect_s": result.get("session_after_redirect_s"),
            "rst_seen_by_attacker": result["rst_seen_by_attacker"],
            "client_exit": result["client_exit"],
        }
        content = json.dumps(summary, indent=2)
        (run / "summary.json").write_text(content + "\n")
        print(content, flush=True)
        if not (summary["criu_ok"] and summary["handover_ports"] == [2] and summary["session_continues"]):
            raise SystemExit("Lượt này chưa đủ dấu vết xác nhận phiên tiếp tục sau chuyển giao.")
    finally:
        cleanup = subprocess.run(["docker", "stop", *CONTAINERS], capture_output=True, text=True)
        if cleanup.returncode:
            print(cleanup.stderr.strip(), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("run", *VIEWS))
    mode = parser.parse_args().mode
    if mode == "run":
        if os.path.realpath(sys.executable) != os.path.realpath(LAB_PYTHON):
            os.execv(LAB_PYTHON, [str(LAB_PYTHON), "-B", "-u", "-m", "demo.exp1_encrypted", "run"])
        run_take()
    else:
        show_log(mode)
