"""Table 2 metrics from the attacker-side PCAP of exp1_tls runs.

    python -m rcd.netexp.analyze_exp1_tls --root results/exp1_tls      # rounds.csv, aggregate.csv
For each run: RTT (TCP timestamp echo, attacker view), throughput of the bulk direction, retransmission
rate, two-sample Kolmogorov-Smirnov p-values over windows of 500 inter-packet intervals (each window
after the redirection against the last window before it; pre-vs-pre windows as control), RSTs seen by
the attacker and whether the application session survived.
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

SERVER_PORT = {"ssh": 4433, "h2": 8443, "mqtt": 1883}
BULK_FROM_CLIENT = {"ssh": True, "h2": False, "mqtt": True}
WIN = 500
MEASURES = ["rtt_pre_ms", "rtt_post_ms", "d_rtt_ms", "th_pre_mbps", "th_post_mbps", "d_th_pct", "retrans_pct",
            "ks_p_min", "ks_p_median", "rst_seen_by_attacker", "session_after_redirect_s"]
# Table 2 acceptance (§4.2.3): dRTT <= 3 ms, |dTh| <= 2 %, retrans < 0.2 %, every KS p > 0.10, no reset,
# and the session goes on after the redirection
CRITERIA = ["d_rtt_le_3ms", "d_th_le_2pct", "retrans_lt_0_2pct", "ks_all_p_gt_0_10", "no_rst", "session_continues"]


def read_flow(pcap: Path, port: int):
    """Packets of the longest-lived connection to `port`: (t, from_client, seq, len, flags, tsval, tsecr)."""
    rows = []
    with pcap.open("rb") as fh:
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
            rows.append((ts, t.dport == port, cport, t.seq, ip_len, int(t.flags), tsval, tsecr))
    df = pd.DataFrame(rows, columns=["t", "c2s", "cport", "seq", "len", "flags", "tsval", "tsecr"])
    main = df.groupby("cport")["t"].agg(lambda s: s.max() - s.min()).idxmax()
    return df[df.cport == main].reset_index(drop=True)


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


def ks_windows(ipi_pre: np.ndarray, ipi_post: np.ndarray) -> dict:
    if len(ipi_pre) < WIN or len(ipi_post) < WIN:
        return {"ks_p_min": None, "ks_p_median": None, "ks_windows": 0, "ks_control_p": None}
    base = ipi_pre[-WIN:]
    ps = [ks_2samp(base, ipi_post[i:i + WIN]).pvalue for i in range(0, len(ipi_post) - WIN + 1, WIN)]
    ctrl = ks_2samp(ipi_pre[-2 * WIN:-WIN], base).pvalue if len(ipi_pre) >= 2 * WIN else None
    return {"ks_p_min": float(min(ps)), "ks_p_median": float(np.median(ps)), "ks_windows": len(ps),
            "ks_control_p": None if ctrl is None else float(ctrl)}


def analyse(run: Path) -> dict:
    meta = json.loads((run / "meta.json").read_text())
    proto = meta["proto"]
    ev = pd.read_csv(run / "controller" / "events.csv")
    done = ev[ev.event == "handover_done"]["t"]
    t_red = float(done.iloc[0]) if len(done) else None
    df = read_flow(run / "a1.pcap", SERVER_PORT[proto])
    bulk = df[df.c2s == BULK_FROM_CLIENT[proto]]
    out = {"run": run.name, "proto": proto, "redirected": t_red is not None,
           "alert_pkt": next((json.loads(x).get("c2s_pkts") for x in ev[ev.event == "alert"]["detail"]), None),
           "rst_seen_by_attacker": int(((df["flags"] & dpkt.tcp.TH_RST) > 0).sum()),
           "client_exit": meta.get("client_exit")}
    if t_red is None:
        return {**out, "session_continues": False}
    last = df.t.max()
    w = min(20.0, t_red - df.t.min(), last - t_red)
    rtt = rtt_samples(df)
    pre, post = rtt[(rtt.t < t_red) & (rtt.t >= t_red - w)], rtt[(rtt.t > t_red) & (rtt.t <= t_red + w)]
    bpre = bulk[(bulk.t < t_red) & (bulk.t >= t_red - w)]
    bpost = bulk[(bulk.t > t_red) & (bulk.t <= t_red + w)]
    th_pre = bpre.len.sum() * 8 / w / 1e6 if w > 0 else float("nan")
    th_post = bpost.len.sum() * 8 / w / 1e6 if w > 0 else float("nan")
    ipi = np.diff(bulk.t.to_numpy())
    tb = bulk.t.to_numpy()[1:]
    out.update({
        # the application session survived: traffic until the workload's own end (5 s slack), no reset
        "session_continues": bool(last >= meta["t_start"] + meta["seconds"] - 5 and out["rst_seen_by_attacker"] == 0),
        "window_s": round(w, 2), "session_after_redirect_s": round(last - t_red, 2),
        "rtt_pre_ms": pre.rtt_ms.mean(), "rtt_post_ms": post.rtt_ms.mean(),
        "d_rtt_ms": post.rtt_ms.mean() - pre.rtt_ms.mean(),
        "th_pre_mbps": th_pre, "th_post_mbps": th_post,
        "d_th_pct": 100 * (th_post - th_pre) / th_pre if th_pre else float("nan"),
        "retrans_pct": retrans_rate(bulk[bulk.t <= t_red + w]),
        **ks_windows(ipi[tb < t_red], ipi[tb > t_red]),
    })
    log = run / "client.log"
    out["client_log_tail"] = log.read_text(errors="replace")[-300:] if log.exists() else ""
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=Path("results/exp1_tls"))
    a = ap.parse_args()
    rows = [analyse(d) for d in sorted(a.root.iterdir())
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
