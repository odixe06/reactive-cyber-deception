"""Exp2 metrics, identical for every arm: paper criteria plus continuity/stealth/exposure.

    python -m experiments.exp2.analysis --root results/trial/exp2/<cohort>
Per run -> metrics_run.json; per cohort -> runs.csv, aggregate.csv (N, mean, sample SD,
pass rates). A missing measurement stays None (unknown), never a pass.
"""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re

import dpkt
import numpy as np
import pandas as pd

REQUEST = re.compile(r"sent=(\d+) Hello, server1 test")
REPLY = "Hello, 10.0.0.3! This is server1"
SERVER_IP = "10.0.0.1"
# Paper criteria first; the rest are added criteria (docs/decisions.md 2026-11-16).
CRITERIA = ("alert_at_100", "redirected", "cut_by_101", "no_loss", "no_rst", "same_ip_mac", "no_extra_hop",
            "size_unchanged", "no_server_retrans", "no_client_retrans", "header_unchanged",
            "exactly_once", "victim_unexposed")


def served(path):
    """Request ids one server processed, from its own application log."""
    stream = "".join(row[2] for row in csv.reader(path.open()) if len(row) > 2)
    return list(map(int, REQUEST.findall(stream)))


def clock_step_ms(points, start, done):
    """Server TSval clock: fit before the cut, median residual after it (ms). None = unknown."""
    pre = np.array([(t, v) for t, v in points if t < start], float)
    post = np.array([(t, v) for t, v in points if t > done], float)
    if len(pre) < 20 or not len(post):
        return None
    t0, v0 = pre[0]
    unwrap = lambda a: np.column_stack((a[:, 0] - t0, ((a[:, 1] - v0 + 2**31) % 2**32) - 2**31))  # noqa: E731
    pre, post = unwrap(pre), unwrap(post)
    rate, intercept = np.polyfit(pre[:, 0], pre[:, 1], 1)
    if rate <= 0:
        return None
    return float(np.median(post[:, 1] - rate * post[:, 0] - intercept) * 1000 / rate)


def capture(pcap, start, done):
    """Attacker-side view (a1.pcap): what the attacker can observe before/after the cut."""
    phases = {"pre": [], "post": []}
    points, seen_server, seen_client = [], set(), set()
    out = {"rst_seen": 0, "server_retrans": 0, "client_retrans": 0}
    with pcap.open("rb") as fh:
        for ts, frame in dpkt.pcap.Reader(fh):
            eth = dpkt.ethernet.Ethernet(frame)
            ip = eth.data
            if not isinstance(ip, dpkt.ip.IP) or not isinstance(ip.data, dpkt.tcp.TCP):
                continue
            tcp = ip.data
            out["rst_seen"] += bool(tcp.flags & dpkt.tcp.TH_RST)
            if dpkt.utils.inet_to_str(ip.src) != SERVER_IP:
                if tcp.data:
                    out["client_retrans"] += tcp.seq in seen_client
                    seen_client.add(tcp.seq)
                continue
            if not tcp.data:
                continue
            out["server_retrans"] += tcp.seq in seen_server
            seen_server.add(tcp.seq)
            opts = dpkt.tcp.parse_opts(tcp.opts)
            tsval = next((int.from_bytes(v[:4], "big") for k, v in opts if k == 8), None)
            if tsval is not None:
                points.append((ts, tsval))
            phase = "pre" if start is None or ts < start else "post" if ts > done else None
            if phase:
                phases[phase].append({"mac": dpkt.utils.mac_to_str(eth.src), "ttl": ip.ttl, "frame": len(frame),
                                      "header": json.dumps([ip.hl * 4 + tcp.off * 4, [k for k, _ in opts]])})
    field = lambda phase, name: sorted({p[name] for p in phases[phase]})  # noqa: E731
    both = bool(phases["pre"] and phases["post"])
    out.update(server_macs=sorted(set(field("pre", "mac") + field("post", "mac"))), server_ttls=sorted(set(field("pre", "ttl") + field("post", "ttl"))),
               header_pre=field("pre", "header"), header_post=field("post", "header"),
               frame_pre=field("pre", "frame"), frame_post=field("post", "frame"),
               post_cut_server_packets=len(phases["post"]),
               same_ip_mac=len(set(field("pre", "mac") + field("post", "mac"))) == 1 if both else None,
               no_extra_hop=field("pre", "ttl") == field("post", "ttl") and len(field("pre", "ttl")) == 1 if both else None,
               size_unchanged=field("pre", "frame") == field("post", "frame") if both else None,
               header_unchanged=field("pre", "header") == field("post", "header") if both else None,
               ts_clock_step_ms=clock_step_ms(points, start, done) if start is not None else None)
    return out


def run_metrics(run):
    run = Path(run)
    count = json.loads((run / "meta.json").read_text())["count"]
    events = list(csv.DictReader((run / "controller/events.csv").open()))
    first = lambda name, **match: next(((float(e["t"]), json.loads(e["detail"])) for e in events if e["event"] == name  # noqa: E731
                                        and all(json.loads(e["detail"]).get(k) == v for k, v in match.items())), (None, {}))
    names = Counter(e["event"] for e in events)
    t_alert, alert = first("alert", msg="MIGRATE")
    t_prepare, _ = first("alert", msg="PREPARE")
    t_request, _ = first("clone_requested")
    t_ready, ready = first("clone_ready")
    t_start, start = first("handover_start")
    t_done, _ = first("handover_done")
    t_block, block = first("selective_block_start")
    clone = ready.get("clone", {})

    rtt = pd.read_csv(run / "rtt_a1.csv")
    rtt = rtt[rtt.i > 0]
    ok = rtt[rtt.reply == REPLY]
    ms = ok.set_index("i").rtt_ms.astype(float)
    sent = rtt.set_index("i").t_send.astype(float)
    reference = ms[(ms.index >= 50) & (ms.index < 95)].median()  # undisturbed window, as Exp1

    victim = served(run / "victim_server.csv") if (run / "victim_server.csv").exists() else None
    clones = [i for p in sorted(run.glob("clone*_server.csv")) for i in served(p)]
    ledger = Counter((victim or []) + clones)
    alert_id = alert.get("alert_request_id")
    if alert_id is None and t_alert is not None:
        alert_id = int(sent[sent <= t_alert].index.max())
    exposed = [i for i in (victim or []) if alert_id is not None and i > alert_id]
    cut_id = min(clones) if clones else None
    after = ms[ms.index >= alert_id] if alert_id is not None else ms.iloc[0:0]
    post_cut = ms[ms.index > cut_id + 1] if cut_id is not None else ms.iloc[0:0]

    row = {"completed_replies": len(ok), "lost": count - len(ok),
           "alert_request_id": alert_id, "prepare_lead_s": t_alert - t_prepare if t_alert and t_prepare else None,
           "first_clone_request_id": cut_id, "handover_c2s_pkts": start.get("c2s_pkts"),
           "selective_block_request": block.get("c2s_pkts"),
           "alert_to_ready_s": t_ready - t_alert if t_ready and t_alert else None,
           "alert_to_cut_s": t_done - t_alert if t_done and t_alert else None,
           "handover_s": t_done - t_start if t_done and t_start else None,
           # Victim protection: requests the real victim served after the alert.
           "victim_post_alert_requests": len(exposed) if victim is not None and alert_id is not None else None,
           "victim_post_alert_bytes": sum(len(f"sent={i} Hello, server1 test") for i in exposed) if victim is not None and alert_id is not None else None,
           # Continuity: every request processed once, by exactly one server.
           "requests_missing": sum(1 for i in range(1, count + 1) if not ledger[i]) if victim is not None else None,
           "requests_duplicated": sum(1 for n in ledger.values() if n > 1) if victim is not None else None,
           # Attacker-visible timing.
           "rtt_median_ms": ms.median(), "rtt_reference_ms": reference,
           "rtt_max_post_alert_ms": after.max() if len(after) else None,
           "pause_ms": after.max() - reference if len(after) else None,
           "rtt_post_cut_shift_ms": post_cut.median() - reference if len(post_cut) else None,
           **{k: clone.get(k) for k in ("kpi2_ready_s", "boot_s", "kpi1_rss_mb_peak", "kpi1_overlay_mb", "kpi1_host_cpu_pct_mean_boot")},
           **{f"events_{k}": names[k] for k in ("react_error", "handover_failed", "clone_failed", "prepare_error",
                                                 "clone_wait_ack_forwarded", "handover_unbuffered_forward")}}
    samples = pd.read_csv(run / "controller/samples.csv")
    row.update(controller_cpu_pct_mean=samples.proc_cpu_pct.mean(), controller_rss_mb_max=samples.proc_rss_mb.max())
    row.update(capture(run / "a1.pcap", t_start, t_done) if t_done is not None else capture(run / "a1.pcap", None, None))
    redirected = bool(clones) and t_done is not None
    row.update(alert_at_100=alert_id == 100, redirected=redirected,
               cut_by_101=cut_id is not None and cut_id <= 101, no_loss=len(ok) == count,
               no_rst=row["rst_seen"] == 0, no_server_retrans=row["server_retrans"] == 0,
               no_client_retrans=row["client_retrans"] == 0,
               exactly_once=row["requests_missing"] == 0 and row["requests_duplicated"] == 0 if victim is not None else None,
               victim_unexposed=row["victim_post_alert_requests"] == 0 if row["victim_post_alert_requests"] is not None else None)
    return json.loads(pd.Series(row, dtype=object).to_json())  # numpy scalars/NaN -> plain JSON


def cohort(root):
    root, rows = Path(root), []
    for study in sorted(root.glob("*/r*/study.json")):
        run = study.parent
        if not (run / "meta.json").exists() or (run / "environment_invalid.json").exists():
            continue
        row = run_metrics(run)
        rows.append({"arm": json.loads(study.read_text())["arm"], "rep": int(run.name[1:]), **row})
    runs = pd.DataFrame(rows)
    control_map = json.loads((root / "control_map.json").read_text())
    medians = runs.set_index(["arm", "rep"]).rtt_median_ms
    runs["rtt_median_minus_control_ms"] = [
        medians.get((r.arm, r.rep)) - medians.get((control_map[r.arm], r.rep)) if (control_map.get(r.arm), r.rep) in medians.index else None
        for r in runs.itertuples()]
    listed = [c for c in runs.columns if runs[c].map(lambda v: isinstance(v, list)).any()]
    runs.drop(columns=listed).to_csv(root / "runs.csv", index=False)
    summary = []
    for arm, group in runs.groupby("arm", sort=False):
        line = {"arm": arm, "N": len(group)}
        for name in group.columns.drop(["arm", "rep"] + listed):
            values = group[name].dropna()
            if name in CRITERIA:
                line[f"{name}_pass"], line[f"{name}_known"] = int(values.astype(bool).sum()), len(values)
            elif len(values):
                values = values.astype(float)
                line[f"{name}_mean"], line[f"{name}_sd"] = values.mean(), values.std(ddof=1) if len(values) > 1 else None
        summary.append(line)
    pd.DataFrame(summary).to_csv(root / "aggregate.csv", index=False)
    return runs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, required=True)
    print(cohort(parser.parse_args().root).drop(columns=["rep"]).groupby("arm").mean(numeric_only=True).T.to_string())
