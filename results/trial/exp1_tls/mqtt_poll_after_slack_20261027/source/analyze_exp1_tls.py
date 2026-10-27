"""Table 2 metrics from the attacker-side PCAP of exp1_tls runs.

    python -m rcd.netexp.analyze_exp1_tls --root results/official/exp1_tls --ctrl results/official/exp1_tls_ctrl   # rounds.csv, aggregate.csv
Run k of a protocol (redirected: live migration of the victim VM) is compared with control run k (the alert is
only logged) on the same window [r, r + 20 s], r = redirection time from the flow's first packet (user,
2026-10-23, docs/deviations.md N14: inside one run the window before the alert holds the handshake and slow
start). "pre" = control, "post" = redirected: RTT (TCP timestamp echo, median), throughput of the bulk
direction, retransmission rate of the redirected run, two-sample Kolmogorov-Smirnov p-values over windows of
500 inter-packet intervals (i-th window of each run), RSTs seen by the attacker, whether the session survived.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import dpkt
import numpy as np
import pandas as pd
from scipy.stats import ks_2samp

from .aggregate import write as write_aggregate

W = 20.0
SERVER_PORT = {"ssh": 4433, "h2": 8443, "mqtt": 1883}
BULK_FROM_CLIENT = {"ssh": True, "h2": False, "mqtt": True}
WIN = 500
MEASURES = ["rtt_pre_ms", "rtt_post_ms", "d_rtt_ms", "th_pre_mbps", "th_post_mbps", "d_th_pct", "retrans_pct",
            "ks_p_min", "ks_p_median", "rst_seen_by_attacker", "session_after_redirect_s", "migrate_s"]
# Table 2 acceptance (§4.2.3): dRTT <= 3 ms, |dTh| <= 2 %, retrans < 0.2 %, every KS p > 0.10, no reset,
# and the session goes on after the redirection
CRITERIA = ["d_rtt_le_3ms", "d_th_le_2pct", "retrans_lt_0_2pct", "ks_all_p_gt_0_10", "no_rst", "session_continues"]


def read_flow(pcap: Path, port: int):
    """Packets of the longest-lived connection to `port`: (t, from_client, seq, len, flags, tsval, tsecr)."""
    rows = []
    with pcap.open("rb") as fh:
        magic = fh.read(4)
        fh.seek(0)
        resolution = 10**9 if magic in (b"\x4d\x3c\xb2\xa1", b"\xa1\xb2\x3c\x4d") else 10**6
        for ts, buf in dpkt.pcap.Reader(fh):
            ip = dpkt.ethernet.Ethernet(buf).data
            if not isinstance(ip, dpkt.ip.IP) or not isinstance(ip.data, dpkt.tcp.TCP):
                continue
            t = ip.data
            if port not in (t.sport, t.dport):
                continue
            tsval = tsecr = None
            for kind, data in dpkt.tcp.parse_opts(t.opts):
                if kind == dpkt.tcp.TCP_OPT_TIMESTAMP and len(data) == 8:
                    tsval, tsecr = int.from_bytes(data[:4], "big"), int.from_bytes(data[4:], "big")
            cport = t.sport if t.dport == port else t.dport
            ip_len = ip.len - ip.hl * 4 - t.off * 4  # payload length from headers (capture is truncated)
            rows.append((float(ts), t.dport == port, cport, t.seq, ip_len, int(t.flags), tsval, tsecr,
                         round(ts * resolution)))
    df = pd.DataFrame(rows, columns=["t", "c2s", "cport", "seq", "len", "flags", "tsval", "tsecr", "t_ticks"])
    main = df.groupby("cport")["t"].agg(lambda s: s.max() - s.min()).idxmax()
    flow = df[df.cport == main].reset_index(drop=True)
    flow.attrs["timestamp_resolution"] = resolution
    return flow


def rtt_samples(df: pd.DataFrame) -> pd.DataFrame:
    """Attacker-perceived RTT: first send of each client TSval until the first server echo of it."""
    sent = df[df.c2s & df.tsval.notna()].drop_duplicates("tsval")[["t", "tsval"]].set_index("tsval")["t"]
    echo = df[~df.c2s & df.tsecr.notna()].drop_duplicates("tsecr")[["t", "tsecr"]]
    echo = echo[echo.tsecr.isin(sent.index)]
    return pd.DataFrame({"t": echo.t.to_numpy(), "rtt_ms": (echo.t.to_numpy() - sent.loc[echo.tsecr].to_numpy()) * 1000})


def retrans_rate(d: pd.DataFrame) -> float:
    data = d[d.len > 0]
    seen, re_ = set(), 0
    for s in data.seq:
        re_ += s in seen
        seen.add(s)
    return 100 * re_ / len(data) if len(data) else float("nan")


def window(run: Path, proto: str, r: float, w: float) -> dict:
    """Attacker-side metrics of `run` in [r, r + w] seconds after its flow's first packet."""
    df = read_flow(run / "a1.pcap", SERVER_PORT[proto])
    lo, hi = df.t.min() + r, df.t.min() + r + w
    rtt = rtt_samples(df)
    bulk = df[df.c2s == BULK_FROM_CLIENT[proto]]
    b = bulk[(bulk.t >= lo) & (bulk.t <= hi)]
    # median: a few samples wait for the receiver's delayed-ACK timer and move the mean of a run by up to
    # 30 ms, while the median stays within 1 ms of the path RTT in every run (2026-10-23)
    return {"rtt": rtt[(rtt.t >= lo) & (rtt.t <= hi)].rtt_ms.median(), "th": b.len.sum() * 8 / w / 1e6,
            "retrans": retrans_rate(b),
            # Subtract native integer ticks before converting to seconds. Epoch-float subtraction
            # otherwise splits equal microsecond intervals and destroys sub-microsecond precision.
            "ipi": np.diff(b.t_ticks.to_numpy(np.int64)) / df.attrs["timestamp_resolution"]}


def redirection(run: Path, proto: str) -> float | None:
    """Seconds from the flow's first packet to the end of the redirection (handover_done)."""
    ev = pd.read_csv(run / "controller" / "events.csv")
    done = ev[ev.event == "handover_done"]["t"]
    if not len(done):
        return None
    return float(done.iloc[0]) - read_flow(run / "a1.pcap", SERVER_PORT[proto]).t.min()


def compare(a: dict, b: dict) -> dict:
    """a = test window, b = reference window; KS on the i-th 500-IPI window of each."""
    n = min(len(a["ipi"]), len(b["ipi"])) // WIN
    ps = [ks_2samp(a["ipi"][i * WIN:(i + 1) * WIN], b["ipi"][i * WIN:(i + 1) * WIN]).pvalue for i in range(n)]
    return {"rtt_test": a["rtt"], "rtt_ref": b["rtt"], "d_rtt_ms": a["rtt"] - b["rtt"],
            "th_test": a["th"], "th_ref": b["th"], "d_th_pct": 100 * (a["th"] - b["th"]) / b["th"] if b["th"] else np.nan,
            "retrans_pct": a["retrans"], "ks_windows": n,
            "ks_p_min": min(ps) if ps else np.nan, "ks_p_median": float(np.median(ps)) if ps else np.nan}


def analyse(run: Path, ctrl: Path) -> dict:
    meta = json.loads((run / "meta.json").read_text())
    proto = meta["proto"]
    ev = pd.read_csv(run / "controller" / "events.csv")
    df = read_flow(run / "a1.pcap", SERVER_PORT[proto])
    alert = next((json.loads(x) for x in ev[ev.event == "alert"]["detail"]), {})
    alert_pkt = alert.get("c2s_pkts")
    if "alert_seq" in alert:
        ps = df[df.c2s & (df.len > 0) & ((df["flags"] & 0x18) == 0x18)]
        hits = np.flatnonzero(ps.seq.to_numpy() == alert["alert_seq"])
        if len(hits):
            alert_pkt = int(hits[0]) + 1
    out = {"run": run.name, "proto": proto,
           "alert_pkt": alert_pkt,
           "alert_controller_data_pkts": alert.get("c2s_pkts"),
           "rst_seen_by_attacker": int(((df["flags"] & dpkt.tcp.TH_RST) > 0).sum()),
           "client_exit": meta.get("client_exit")}
    mig = run / "migrate.json"
    out["migrate_s"] = None
    if mig.exists():
        transfer = json.loads(mig.read_text().splitlines()[0])
        if "wall_s" in transfer:
            out.update(migrate_s=transfer["wall_s"], migrate_time_source="agent_wall")
        else:
            out.update(migrate_s=transfer["dump_s"] + transfer["restore_s"],
                       migrate_time_source="checkpoint_phases_excludes_path_switch")
    r = redirection(run, proto)
    out["redirected"] = r is not None
    if r is None:
        return {**out, "session_continues": False}
    last = df.t.max()
    # the application session survived: traffic until the workload's own end (5 s slack), no reset
    out["session_continues"] = bool(last >= meta["t_start"] + meta["seconds"] - 5 and out["rst_seen_by_attacker"] == 0)
    out["session_after_redirect_s"] = round(last - df.t.min() - r, 2)
    if not (ctrl / "meta.json").exists():
        return out
    w = min(W, meta["seconds"] - 3 - r)
    c = compare(window(run, proto, r, w), window(ctrl, proto, r, w))
    out.update({"control": ctrl.name, "r_s": round(r, 2), "window_s": round(w, 2),
                "rtt_pre_ms": c["rtt_ref"], "rtt_post_ms": c["rtt_test"], "d_rtt_ms": c["d_rtt_ms"],
                "th_pre_mbps": c["th_ref"], "th_post_mbps": c["th_test"], "d_th_pct": c["d_th_pct"],
                "retrans_pct": c["retrans_pct"], "ks_p_min": c["ks_p_min"], "ks_p_median": c["ks_p_median"],
                "ks_windows": c["ks_windows"]})
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=Path("results/official/exp1_tls"))
    ap.add_argument("--ctrl", type=Path, default=Path("results/official/exp1_tls_ctrl"))
    a = ap.parse_args()
    rows = [analyse(d, a.ctrl / d.name) for d in sorted(a.root.iterdir())
            if re.match(r"^(ssh|h2|mqtt)_r\d+$", d.name) and (d / "meta.json").exists()]
    df = pd.DataFrame(rows)
    for c in MEASURES:
        if c not in df:
            df[c] = np.nan
    df["d_rtt_le_3ms"] = df.d_rtt_ms <= 3
    df["d_th_le_2pct"] = df.d_th_pct.abs() <= 2
    df["retrans_lt_0_2pct"] = df.retrans_pct < 0.2
    df["ks_all_p_gt_0_10"] = df.ks_p_min > 0.10
    df["no_rst"] = df.rst_seen_by_attacker == 0
    write_aggregate(df, a.root, ["proto"], MEASURES, CRITERIA)


if __name__ == "__main__":
    main()
