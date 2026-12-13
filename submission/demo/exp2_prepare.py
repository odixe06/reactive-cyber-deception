"""Run Exp2 prepare_70 and show its clone, backend and client evidence."""

import argparse
import csv
import json
import subprocess
import time

from submission.demo.exp1_two import CONTAINERS, LAB_PYTHON, ROOT, create_take

LATEST = ROOT / "submission/demo/runs/exp2_prepare_latest"
EVENTS = {
    "alert", "clone_requested", "clone_ready", "selective_block_start", "prehandshake_start",
    "handover_start", "handover_done", "prepare_error", "clone_failed",
    "handover_failed", "react_error",
}
LEDGER = {
    "first_clone_request_id": "Request đầu tiên tại clone",
    "victim_post_alert_requests": "Request sau mốc MIGRATE còn được victim xử lý",
    "requests_missing": "ID thiếu trong log hai backend",
    "requests_duplicated": "ID bị xử lý lặp",
    "exactly_once": "Mỗi ID được xử lý đúng một lần",
}
CLIENT = {
    "completed_replies": "Reply hợp lệ (dự kiến 125)",
    "lost": "Reply hợp lệ còn thiếu",
    "rst_seen": "TCP reset trong PCAP client",
    "prepare_lead_s": "PREPARE đi trước MIGRATE (s)",
    "kpi2_ready_s": "Từ yêu cầu tạo clone đến khi sẵn sàng (s)",
    "alert_to_ready_s": "Clone sẵn sàng so với MIGRATE (s, âm = sẵn sàng trước)",
    "alert_to_cut_s": "MIGRATE đến handover_done (s)",
    "handover_s": "handover_start đến handover_done (s)",
    "rtt_reference_ms": "RTT tham chiếu, median request 50–94 (ms)",
    "rtt_max_post_alert_ms": "RTT cao nhất từ mốc MIGRATE (ms)",
    "pause_ms": "RTT cao nhất từ MIGRATE trừ RTT tham chiếu (ms)",
}


def run_take():
    active = subprocess.check_output(["docker", "ps", "--format", "{{.Names}}"], text=True)
    if set(active.splitlines()).intersection(CONTAINERS):
        raise SystemExit("Stack RCD đang chạy. Đợi lượt trước dừng rồi bắt đầu.")
    for required in (ROOT / "lab/images/victim-no-honeydata.qcow2", ROOT / "results/keys/client_key"):
        if not required.is_file():
            raise SystemExit(f"Thiếu asset lab: {required}")
    take = create_take(LATEST, "demo_prepare_", "prepare_70/r1")
    command = [str(LAB_PYTHON), "-B", "-u", "-m", "experiments.exp2.run",
               "--stage", "trial", "--arms", "prepare_70", "--reps", "1", "--out", str(take)]
    result = None
    try:
        result = subprocess.run(command, cwd=ROOT)
        if result.returncode:
            raise SystemExit(result.returncode)
    finally:
        (take / "demo_status.json").write_text(json.dumps({"exit": result.returncode if result else None}))
        cleanup = subprocess.run(["docker", "stop", *CONTAINERS], capture_output=True, text=True)
        if cleanup.returncode:
            print(cleanup.stderr.strip(), flush=True)


def show_events(run):
    command = ["tail", "-q", "-n", "+1", "-F", str(run / "controller/events.csv")]
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True) as tail:
        try:
            for timestamp, name, _, detail in csv.reader(tail.stdout):
                if name not in EVENTS:
                    continue
                info = json.loads(detail)
                if name == "clone_ready":
                    clone = info["clone"]
                    info = {k: clone[k] for k in ("port", "kpi2_ready_s") if k in clone}
                print(timestamp, name, json.dumps(info, ensure_ascii=False), flush=True)
        except KeyboardInterrupt:
            pass
        finally:
            if tail.poll() is None:
                tail.terminate()


def show_metrics(run, mode):
    print("Đang chờ runner hoàn tất phép đo prepare_70.", flush=True)
    path = run / "metrics_run.json"
    status = run.parents[1] / "demo_status.json"
    while True:
        if path.is_file():
            try:
                metrics = json.loads(path.read_text())
                break
            except json.JSONDecodeError:
                pass
        if status.is_file():
            raise SystemExit("Lượt chạy dừng trước khi có bảng kết quả. Xem terminal 1.")
        time.sleep(1)
    if mode == "integrity":
        study = json.loads((run / "study.json").read_text())
        print(f"Arm: {study['arm']} | handover_integrity: {study['config']['handover_integrity']}")
    fields = LEDGER if mode == "integrity" else CLIENT
    for key, label in fields.items():
        value = metrics.get(key)
        if isinstance(value, float):
            value = f"{value:.3f}"
        print(f"{label}: {'chưa đo được' if value is None else value}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("run", "events", "integrity", "client"))
    mode = parser.parse_args().mode
    if mode == "run":
        run_take()
        return
    if not LATEST.is_file():
        raise SystemExit("Chạy terminal 1 trước và đợi dòng Take:.")
    run = ROOT / LATEST.read_text().strip()
    print(f"Take: {run.relative_to(ROOT)}", flush=True)
    if mode == "events":
        show_events(run)
    else:
        show_metrics(run, mode)


if __name__ == "__main__":
    main()
