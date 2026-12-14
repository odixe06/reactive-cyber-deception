"""Common plaintext Exp1 checks beyond reply count; same metrics for every arm.

Backend CSV chunks are joined per client/endpoint before parsing request IDs,
so a normal split/coalesced recv is not counted as a missing application request.
Header/window phases exclude one second around the first/last handover.
"""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import re
from statistics import median

import dpkt
import numpy as np
import pandas as pd

from rcd.netexp.snort_stats import daq_stats

REQUEST = re.compile(r"sent=(\d+) Hello, server1 test")


def timestamp_clock(points, starts, dones):
    """Fit the pre-cut timestamp clock; report each post-cut phase in milliseconds.

    Estimate ticks/second from this flow rather than assuming a timestamp rate.
    A missing timestamp phase remains unknown, never a zero-error success.
    """
    result = {"timestamp_pre_rate_hz": None, "timestamp_phase_residual_ms": [],
              "timestamp_clock_residual_abs_max_ms": None}
    if not points or not starts:
        return result
    t0, v0 = points[0]
    values = np.array([(t-t0, ((v-v0+2**31) % 2**32)-2**31) for t, v in points])
    pre = values[values[:, 0] < min(starts)-t0-1]
    if len(pre) < 20 or np.ptp(pre[:, 0]) < 1:
        return result
    rate, intercept = np.polyfit(pre[:, 0], pre[:, 1], 1)
    if rate <= 0:
        return result
    residuals = []
    for i, done in enumerate(dones):
        upper = starts[i+1]-t0-1 if i+1 < len(starts) else float("inf")
        phase = values[(values[:, 0] > done-t0+1) & (values[:, 0] < upper)]
        residuals.append(float(np.median(phase[:, 1]-rate*phase[:, 0]-intercept)*1000/rate) if len(phase) else None)
    result.update(timestamp_pre_rate_hz=float(rate), timestamp_phase_residual_ms=residuals,
                  timestamp_clock_residual_abs_max_ms=max((abs(x) for x in residuals if x is not None), default=None))
    return result


def audit_run(run):
    meta = json.loads((run / "meta.json").read_text())
    count = meta["count"]
    events = list(csv.DictReader((run / "controller/events.csv").open()))
    ids_requests, ids_packets = defaultdict(set), defaultdict(set)
    for path in sorted((run / "pcap").glob("post_collector_*.pcap")):
        with path.open("rb") as fh:
            for _, frame in dpkt.pcap.Reader(fh):
                ip_packet = dpkt.ethernet.Ethernet(frame).data
                if not isinstance(ip_packet, dpkt.ip.IP) or not isinstance(ip_packet.data, dpkt.tcp.TCP):
                    continue
                segment = ip_packet.data
                if segment.dport != 11111 or not segment.data:
                    continue
                source = dpkt.utils.inet_to_str(ip_packet.src)
                request_ids = set(map(int, REQUEST.findall(segment.data.decode(errors="replace"))))
                ids_requests[source].update(request_ids)
                ids_packets[(source, segment.seq, segment.ack)].update(request_ids)
    output = []
    for path in sorted(run.glob("rtt_*.csv")):
        attacker = path.stem.removeprefix("rtt_")
        ip = {"a1": "10.0.0.3", "a2": "10.0.0.4"}[attacker]
        rows = [r for r in csv.DictReader(path.open()) if int(r["i"]) > 0]
        echo_lines = meta.get("workload") == "echo_lines"
        def expected_reply(row):
            return f"sent={row['i']} Hello, server1 test" if echo_lines else f"Hello, {ip}! This is server1"
        good = [r for r in rows if r["reply"] == expected_reply(r)]
        received = [r for r in rows if r["reply"] not in ("", "TIMEOUT")]
        wrong_shape = [r for r in received if (REQUEST.fullmatch(r["reply"]) is None if echo_lines else r["reply"] != expected_reply(r))]
        rtts = [float(r["rtt_ms"]) for r in received if r["rtt_ms"]]  # observed recv delay, correctness reported separately
        pre_rtts = [float(r["rtt_ms"]) for r in received if r["rtt_ms"] and 50 <= int(r["i"]) < 95]
        attack_ids = set(range(98, 106)) | (set(range(198, 206)) if meta["case"] == "seq" else set())
        near_rtts = [float(r["rtt_ms"]) for r in received if r["rtt_ms"] and int(r["i"]) in attack_ids]
        expected = set(range(1, count + 1))
        executions, endpoint_ids, unparsed = Counter(), {}, 0
        for endpoint in ("victim", "honey"):
            streams = defaultdict(str)
            for row in csv.reader((run / f"{endpoint}.csv").open()):
                if row[1].split(":")[0] == ip:
                    streams[row[1]] += row[2]
            ids = []
            for stream in streams.values():
                ids.extend(map(int, REQUEST.findall(stream)))
                unparsed += len(REQUEST.sub("", stream).encode())
            endpoint_ids[endpoint] = ids
            executions.update(ids)
        flow_events = [e for e in events if f"'{ip}'" in e["flow"]]
        alerts = [json.loads(e["detail"]) for e in flow_events if e["event"] == "alert"]
        alert_ids = [[e["alert_request_id"]] if e.get("alert_request_id") is not None else sorted(ids_packets[(ip, e["alert_seq"], e["alert_ack"])]) for e in alerts]
        starts = [float(e["t"]) for e in flow_events if e["event"] == "handover_start"]
        dones = [float(e["t"]) for e in flow_events if e["event"] == "handover_done"]
        nominal = [float(r["t_send"]) for r in rows if int(r["i"]) in ([100, 200] if meta["case"] == "seq" else [100])]
        pre_end = min(starts or nominal or [float("inf")]) - 1
        post_start = max(dones or nominal or [float("inf")]) + 1
        phases = {"pre": [], "post": []}
        timestamp_points = []
        captured_ids, windowscale, repeated_seq, seen_seq, rst = set(), 0, 0, set(), 0
        with (run / f"{attacker}.pcap").open("rb") as fh:
            for timestamp, frame in dpkt.pcap.Reader(fh):
                packet = dpkt.ethernet.Ethernet(frame).data
                if not isinstance(packet, dpkt.ip.IP) or not isinstance(packet.data, dpkt.tcp.TCP):
                    continue
                tcp = packet.data
                rst += bool(tcp.flags & dpkt.tcp.TH_RST)
                if tcp.dport == 11111 and tcp.data:
                    captured_ids.update(map(int, REQUEST.findall(tcp.data.decode(errors="replace"))))
                if tcp.sport != 11111:
                    continue
                opts = dpkt.tcp.parse_opts(tcp.opts)
                if tcp.flags & dpkt.tcp.TH_SYN:
                    windowscale = next((v[0] for k, v in opts if k == 3), 0)
                if not tcp.data:
                    continue
                tsval = next((int.from_bytes(v[:4], "big") for k, v in opts if k == 8), None)
                if tsval is not None:
                    timestamp_points.append((timestamp, tsval))
                repeated_seq += tcp.seq in seen_seq
                seen_seq.add(tcp.seq)
                phase = "pre" if timestamp < pre_end else "post" if timestamp > post_start else None
                if phase:
                    phases[phase].append({"header": [packet.hl * 4 + tcp.off * 4, [k for k, _ in opts]],
                                          "timestamps": any(k == 8 for k, _ in opts),
                                          "window": tcp.win << windowscale})
        signatures = {k: sorted({json.dumps(p["header"]) for p in packets}) for k, packets in phases.items()}
        win = {k: median([p["window"] for p in packets]) if packets else None for k, packets in phases.items()}
        output.append({"attacker": attacker, "expected": count, "correct_reply_count": len(good),
                       "echo_probe": echo_lines,
                       "received_reply_count": len(received),
                       "reply_id_mismatches": sum(REQUEST.fullmatch(r["reply"]) is not None and r["reply"] != expected_reply(r) for r in received) if echo_lines else None,
                       "reply_id_accuracy": len(good) / len(received) if echo_lines and received else None,
                       "rtt_mean": float(np.mean(rtts)) if rtts else None,
                       "rtt_p99": float(np.quantile(rtts, .99)) if rtts else None,
                       "rtt_max": max(rtts, default=None),
                       "rtt_nominal_attack_deviation": max((abs(t-median(pre_rtts)) for t in near_rtts), default=None) if pre_rtts else None,
                       "attack_window_received": len(near_rtts), "attack_window_expected": len(attack_ids),
                       "reply_shape_errors": len(wrong_shape),
                       "backend_missing_ids": sorted(expected - executions.keys()),
                       "backend_request_coverage": len(expected & executions.keys()) / count,
                       "backend_duplicate_executions": sum(max(0, v-1) for v in executions.values()),
                       "backend_unparsed_bytes": unparsed, "endpoint_request_ids": endpoint_ids,
                       "pcap_missing_sent_ids": sorted({int(r["i"]) for r in rows} - captured_ids),
                       "ids_missing_sent_ids": sorted(captured_ids - ids_requests[ip]),
                       "alert_request_ids": alert_ids,
                       "cut_packet_counters": [json.loads(e["detail"]).get("c2s_pkts") for e in flow_events if e["event"] == "handover_start"],
                       "rst_seen": rst, "server_repeated_start_seq": repeated_seq,
                       "handovers": len(dones), "handover_ports": [json.loads(e["detail"])["port"] for e in flow_events if e["event"] == "handover_done"],
                       "header_signatures": signatures,
                       "header_fingerprint_changed": signatures["pre"] != signatures["post"] if all(phases.values()) else None,
                       "post_missing_timestamp_fraction": sum(not p["timestamps"] for p in phases["post"]) / len(phases["post"]) if phases["post"] else None,
                       "window_post_pre_ratio": win["post"] / win["pre"] if win["pre"] and win["post"] is not None else None,
                       **timestamp_clock(timestamp_points, starts or nominal, dones or nominal)})
    return output


def run_metrics(run, root, flows):
    match = re.fullmatch(r"(one|two|seq)_(nosat|sat)_r(\d+)", run.name)
    if match is None:
        raise ValueError(f"Unexpected run folder: {run}")
    def valid(field):
        return [f[field] for f in flows if f[field] is not None]
    metadata = json.loads((run / "meta.json").read_text())
    study = json.loads((run / "study.json").read_text()) if (run / "study.json").exists() else {}
    expected_ports = [] if study.get("arm", "").endswith("_control") else [2, 1] if match[1] == "seq" else [2]
    row = {"arm": str(run.parent.relative_to(root)), "case": match[1], "env": match[2],
            "rep": int(match[3]), "run": str(run.relative_to(root)),
            "rtt_mean_clients": float(np.mean(valid("rtt_mean"))) if valid("rtt_mean") else None,
            "rtt_p99_worst_client": max(valid("rtt_p99"), default=None),
            "rtt_max_worst_client": max(valid("rtt_max"), default=None),
            "rtt_nominal_attack_deviation_worst": max(valid("rtt_nominal_attack_deviation"), default=None),
            "attack_window_coverage_min": min(f["attack_window_received"] / f["attack_window_expected"] for f in flows),
            "reply_coverage_min": min(f["correct_reply_count"] / f["expected"] for f in flows),
            "backend_request_coverage_min": min(f["backend_request_coverage"] for f in flows),
            "backend_missing_total": sum(len(f["backend_missing_ids"]) for f in flows),
            "backend_duplicate_executions": sum(f["backend_duplicate_executions"] for f in flows),
            "reply_shape_errors": sum(f["reply_shape_errors"] for f in flows),
            "reply_id_mismatches": sum(valid("reply_id_mismatches")) if valid("reply_id_mismatches") else None,
            "verified_echo_success_all": all(f["correct_reply_count"] == f["expected"] and not f["backend_missing_ids"] and f["backend_unparsed_bytes"] == 0 for f in flows) if all(f["echo_probe"] for f in flows) else None,
            "backend_unparsed_bytes": sum(f["backend_unparsed_bytes"] for f in flows),
            "capture_missing_ids": sum(len(f["pcap_missing_sent_ids"]) for f in flows),
            "ids_missing_sent_ids": sum(len(f["ids_missing_sent_ids"]) for f in flows),
            "handover_route_success_all": all(f["handover_ports"] == expected_ports for f in flows),
            "alert_schedule_success_all": all(f["alert_request_ids"] == [[100], [200]] for f in flows),
            "rst_seen": sum(f["rst_seen"] for f in flows),
            "server_repeated_start_seq": sum(f["server_repeated_start_seq"] for f in flows),
            "header_changed_any": any(valid("header_fingerprint_changed")) if len(valid("header_fingerprint_changed")) == len(flows) else None,
            "post_missing_timestamp_fraction": float(np.mean(valid("post_missing_timestamp_fraction"))) if valid("post_missing_timestamp_fraction") else None,
            "window_post_pre_ratio_max": max(valid("window_post_pre_ratio"), default=None),
            "timestamp_clock_residual_abs_max_ms": max(valid("timestamp_clock_residual_abs_max_ms"), default=None)}
    samples = list(csv.DictReader((run / "controller/samples.csv").open()))
    sent = [r for p in run.glob("rtt_*.csv") for r in csv.DictReader(p.open()) if int(r["i"]) > 0]
    lo, hi = float("-inf"), float("inf")
    if sent:
        lo = min(float(r["t_send"]) for r in sent)
        hi = max(float(r["t_send"]) + (float(r["rtt_ms"]) / 1000 if r["rtt_ms"] else 10) for r in sent)
        samples = [r for r in samples if lo <= float(r["t"]) <= hi] or samples
    cpu = [float(s["proc_cpu_pct"]) for s in samples]
    row.update({"ctrl_cpu_mean": float(np.mean(cpu)), "ctrl_cpu_p95": float(np.quantile(cpu, .95)),
                "ctrl_rss_max": max(float(s["proc_rss_mb"]) for s in samples),
                "packet_in_per_s": (float(samples[-1]["packet_in"]) - float(samples[0]["packet_in"])) / (float(samples[-1]["t"]) - float(samples[0]["t"])) if len(samples) > 1 else None})
    host_all = list(csv.DictReader((run / "host_samples.csv").open()))
    host = [s for s in host_all if lo <= float(s["t"]) <= hi] or host_all
    row.update({"host_cpu_all_cpus_mean": float(np.mean([float(s["host_cpu_pct"]) for s in host])),
                "host_mem_used_max": max(float(s["host_mem_used_mb"]) for s in host)})
    if host and "monotonic_s" in host[0]:
        offsets = [float(s["t"]) - float(s["monotonic_s"]) for s in host]
        row["clock_step_abs_max_ms"] = max((abs(b-a)*1000 for a,b in zip(offsets, offsets[1:])), default=0)
    generators = [json.loads(p.read_text()) for p in run.glob("sat*_paced.json")]
    nominal = metadata["saturators"] / metadata["sat_interval"]
    actual = sum(g["achieved_send_pps"] for g in generators)
    row.update({"nominal_icmp_request_pps": nominal, "actual_icmp_request_pps": actual,
                "generator_reports": len(generators), "generator_rate_fraction": actual / nominal if nominal else None})
    log = run / "ids_stdout.txt"
    daq = daq_stats(log.read_text()) if log.exists() else {"known": False, "counters": {}}
    row.update({"daq_counters_known": daq["known"],
                "daq_received": daq["counters"].get("received"), "daq_dropped": daq["counters"].get("dropped")})
    return row


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, required=True)
    args = ap.parse_args()
    report, rows = {}, []
    for path in sorted(args.root.rglob("meta.json")):
        run = path.parent
        if not (run / "controller/events.csv").exists():
            continue
        flows = audit_run(run)
        report[str(run.relative_to(args.root))] = flows
        rows.append(run_metrics(run, args.root, flows))
    (args.root / "integrity.json").write_text(json.dumps(report, indent=2) + "\n")
    if rows:
        data = pd.DataFrame(rows)
        data.to_csv(args.root / "run_metrics.csv", index=False)
        aggregate = []
        metrics = [k for k in rows[0] if k not in ("arm", "case", "env", "rep", "run")]
        for key, group in data.groupby(["arm", "case", "env"], sort=True):
            row = dict(zip(("arm", "case", "env"), key), N_runs=len(group))
            for field in metrics:
                values = pd.to_numeric(group[field], errors="coerce")
                row.update({f"{field}_mean": values.mean(), f"{field}_sd": values.std(ddof=1), f"{field}_n_valid": values.count()})
            aggregate.append(row)
        pd.DataFrame(aggregate).to_csv(args.root / "aggregate_by_run.csv", index=False)
    print(f"INTEGRITY_AUDIT_RUNS={len(report)}")


if __name__ == "__main__":
    main()
