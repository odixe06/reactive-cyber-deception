"""Run one Exp4 background-load take and display only that take's evidence."""

import argparse
import csv
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from submission.demo.exp1_two import CONTAINERS, LAB_PYTHON, ROOT, create_take

LATEST = ROOT / "submission/demo/runs/exp4_sat_latest"
RUN_NAME = "one_sat_r1"
QUOTA_US = 1300
ICMP_PPS = 40
VIEWS = {"events": "controller/events.csv", "rtt": "rtt_a1.csv"}


def workload_error(run):
    receipt = run / "environment_invalid.json"
    if receipt.is_file():
        invalid = json.loads(receipt.read_text())
        if invalid["reason"] == "temperature_limit":
            return (f"Guard nhiệt dừng lượt chạy: CPU package {invalid['measured_c']:g}°C "
                    f"vượt giới hạn {invalid['limit_c']:g}°C. Xem {receipt}.")
    for name in ("startup_error.txt", "error.txt"):
        if (run / name).is_file():
            return f"Lab chưa khởi động được. Xem {run / name}."
    return f"Lượt chạy chưa hoàn tất. Xem log tại {run}."


def run_take():
    from experiments.exp4 import run as exp4

    active = subprocess.check_output(["docker", "ps", "--format", "{{.Names}}"], text=True)
    if set(active.splitlines()).intersection(CONTAINERS):
        raise SystemExit("Stack RCD đang chạy. Đợi lượt trước dừng rồi bắt đầu.")

    take = create_take(LATEST, "exp4_sat_", RUN_NAME)
    run = take / RUN_NAME
    protocol, limits = exp4.read(exp4.PROTOCOL_PATH), exp4.read(exp4.LIMITS_PATH)
    images = exp4.read(exp4.IMAGE_PATH)["images"]
    period = protocol["cfs_period_us"]
    guard = protocol["housekeeping_guard"]
    manifest = {"quota_us": QUOTA_US, "platform": exp4.boot_profile()}
    env = exp4.environment("baseline", "one")
    env.update(COMPOSE_FILE=f'{env["COMPOSE_FILE"]}:{exp4.HERE / "compose.yaml"}',
               IDS_RULES=exp4.RULES, CONTROLLER_CPU_PERIOD=str(period),
               CONTROLLER_CPU_QUOTA=str(QUOTA_US), CONTROLLER_MEM="4g")
    sensor = exp4.cpu_package_temperature_sensor()

    def preflight(target):
        exp4.verify_stack(target, "before_workload", None, images, QUOTA_US, period)

    started = False
    try:
        exp4.prepare()
        if sensor is None:
            raise RuntimeError("Không tìm thấy sensor nhiệt CPU package.")
        config = json.loads(exp4.sh("docker compose config --format json", env).stdout)
        if not config["networks"]["ctrl"]["internal"]:
            raise RuntimeError("Mạng điều khiển Exp4 phải là mạng nội bộ.")
        exp4.verify_host_policy(take, "campaign_start")
        print(f"Exp4 có tải nền | {QUOTA_US}/{period} µs CPU | RAM 4 GiB | {ICMP_PPS} ICMP request/s",
              flush=True)
        print("Đang kiểm guard nhiệt CPU package.", flush=True)
        if not exp4.wait_until_cool(sensor, limits, take / "thermal_admission.json"):
            raise RuntimeError("CPU package chưa đạt guard nhiệt.")
        started = True
        sources = protocol["icmp_sources"]
        exp4.run_one("one", "sat", 1, protocol["requests_per_run"], sources, sources / ICMP_PPS,
                     take, extra_env=env, sat_mode="paced", sat_payload=protocol["icmp_payload_bytes"],
                     capture_drain_s=2.0, capture_snaplen=0, preflight=preflight,
                     temperature_limit_c=limits["max_cpu_package_c"])
        outcome = run / "outcome.json"
        if not outcome.exists() or not exp4.read(outcome)["completed"]:
            raise RuntimeError(workload_error(run))
        before = exp4.read(run / "cpu_lock_before_workload.json")
        exp4.verify_stack(run, "after_workload", before, images, QUOTA_US, period)
        if exp4.boot_profile() != manifest["platform"]:
            raise RuntimeError("Kernel hoặc boot thay đổi trong lượt đo.")
        exp4.housekeeping_load(run, guard)
        exp4.measure(run, "sat", ICMP_PPS, manifest, protocol)
        print(f"Kết quả lượt này: {run.relative_to(ROOT)}/admitted.json", flush=True)
    except (Exception, KeyboardInterrupt) as error:
        message = str(error) or "Lượt chạy bị dừng."
        (take / "failure.txt").write_text(message + "\n")
        raise SystemExit(message) from error
    finally:
        if started:
            exp4.sh("docker compose stop controller ids lab", env, check=False)


def follow(run, mode):
    command = ["tail", "-q", "-n", "+1", "-F", str(run / VIEWS[mode])]
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True) as tail:
        try:
            for row in csv.reader(tail.stdout):
                if not row:
                    continue
                if mode == "events" and row[1] in {"alert", "handover_start", "handover_done", "handover_failed"}:
                    detail = json.loads(row[3])
                    fields = {k: detail[k] for k in ("msg", "c2s_pkts", "port") if k in detail}
                    print(row[1], json.dumps(fields), flush=True)
                if mode == "rtt":
                    request, sent, rtt, reply = row
                    if request == "i" or int(request) in {1, 99, 100, 101, 120} or (
                        reply in {"", "TIMEOUT"} or reply.startswith("CONNECT_FAILED")
                    ):
                        print(f"{request:>3}  {sent:>17}  {rtt:>8}  {reply}", flush=True)
        except KeyboardInterrupt:
            pass
        finally:
            if tail.poll() is None:
                tail.terminate()


def show_result(run):
    print("Đang chờ kết quả của lượt này.", flush=True)
    result = run / "admitted.json"
    failure = run.parent / "failure.txt"
    while True:
        if result.is_file():
            try:
                metrics = json.loads(result.read_text())["metrics"]
                break
            except json.JSONDecodeError:
                pass
        if failure.is_file():
            raise SystemExit(failure.read_text().strip())
        time.sleep(1)

    load = run / "housekeeping_load.json"
    if load.is_file():
        housekeeping = json.loads(load.read_text())
        print(f"CPU ngoài lab: {housekeeping['mean_cpu_pct']:.2f}% "
              f"(ngưỡng campaign: {housekeeping['limit_cpu_pct']}%)")
    fields = [
        ("actual_icmp_request_pps", "Tải nền thực đo", "ICMP request/s"),
        ("controller_cgroup_cpu_pct_of_quota", "CPU cgroup", "% quota"),
        ("ryu_rss_peak_mib", "Đỉnh RSS Ryu", "MiB"),
        ("rtt_mean_ms", "RTT trung bình", "ms"),
        ("rtt_p99_ms", "RTT p99", "ms"),
        ("correct_replies", "Reply hợp lệ trên 120 request dự kiến", ""),
        ("rst_seen", "TCP RST trong PCAP client", ""),
        ("trigger_at_100", "Alert khớp request 100", ""),
        ("redirected", "Handover sang cổng 2", ""),
    ]
    for key, title, unit in fields:
        value = metrics[key]
        if isinstance(value, float):
            value = f"{value:.2f}"
        print(f"{title}: {'chưa đo được' if value is None else value} {unit}".rstrip())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("run", *VIEWS, "result"))
    mode = parser.parse_args().mode
    if mode == "run":
        if Path(sys.executable).resolve() != LAB_PYTHON.resolve():
            os.execv(LAB_PYTHON, [str(LAB_PYTHON), "-B", "-u", "-m", "demo.exp4_resources", "run"])
        run_take()
        return

    if not LATEST.is_file():
        raise SystemExit("Chạy terminal 1 trước và đợi Take:.")
    run = ROOT / LATEST.read_text().strip()
    print(f"Take: {run.relative_to(ROOT)}", flush=True)
    if mode == "result":
        show_result(run)
    else:
        follow(run, mode)


if __name__ == "__main__":
    main()
