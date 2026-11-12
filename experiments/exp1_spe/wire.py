"""Attacker-tap wire traits around handover_done (control: same offset): server segment size, and for client-to-server
bulk the server's ACK behaviour: data packets per pure ACK and data-to-ACK delay.

    python -m experiments.exp1_spe.wire --redirect <root>/redirect --control <root>/control
"""
from __future__ import annotations

import argparse
from bisect import bisect_left
import json
from pathlib import Path

import dpkt
import numpy as np
import pandas as pd

from experiments.exp1_spe.ks import handover_done
from rcd.netexp.analyze_exp1_tls import BULK_FROM_CLIENT, SERVER_PORT, read_flow

WINDOWS = ((0, 5), (5, 20))  # seconds after handover_done


def modal_segments(df: pd.DataFrame, split_tick: int) -> dict:
    """Most common server payload length on each side of split_tick; None when a side has no payload."""
    data = df[~df.c2s & (df.len > 0)]
    mode = lambda s: int(s.mode().iloc[0]) if len(s) else None  # noqa: E731
    return {"pre": mode(data[data.t_ticks < split_tick].len), "post": mode(data[data.t_ticks >= split_tick].len)}


def retransmits(df: pd.DataFrame, c2s: bool, start_s: float, seconds: float = 20) -> dict:
    """Count bulk packets overlapping previously observed bytes, allowing resegmentation and sequence wrap.
    Previously unseen out-of-order bytes do not count as retransmissions."""
    data = df[(df.c2s == c2s) & (df.len > 0)].sort_values("t", kind="stable")
    raw = data.seq.to_numpy(np.int64)
    seq = raw[0] + np.r_[0, np.cumsum((np.diff(raw) + 2**31) % 2**32 - 2**31)]
    window = (data.t.to_numpy() >= start_s) & (data.t.to_numpy() < start_s + seconds)
    ranges, hits = [], 0
    for lo, size, in_window in zip(seq, data.len, window):
        lo, hi = int(lo), int(lo + size)
        first = bisect_left(ranges, (lo, -1))
        if first and ranges[first - 1][1] >= lo:
            first -= 1
        last, merged_lo, merged_hi, overlaps = first, lo, hi, False
        while last < len(ranges) and ranges[last][0] <= hi:
            left, right = ranges[last]
            overlaps |= max(lo, left) < min(hi, right)
            merged_lo, merged_hi = min(merged_lo, left), max(merged_hi, right)
            last += 1
        ranges[first:last] = [(merged_lo, merged_hi)]
        hits += int(in_window and overlaps)
    return {"retrans": hits, "pct": round(100 * hits / max(int(window.sum()), 1), 3)}


def ack_delays(pcap: Path, port: int, cport: int) -> list[tuple[float, float]]:
    """(ACK time, delay since the client data packet it acknowledges) for exact seq-end matches."""
    sent, out = {}, []
    with pcap.open("rb") as fh:
        for ts, buf in dpkt.pcap.Reader(fh):
            ip = dpkt.ethernet.Ethernet(buf).data
            if not isinstance(ip, dpkt.ip.IP) or not isinstance(ip.data, dpkt.tcp.TCP):
                continue
            t = ip.data
            size = ip.len - ip.hl * 4 - t.off * 4
            if (t.sport, t.dport) == (cport, port) and size > 0:
                sent.setdefault(t.seq + size, float(ts))
            elif (t.sport, t.dport) == (port, cport) and size == 0 and t.ack in sent:
                out.append((float(ts), float(ts) - sent[t.ack]))
    return out


def ack_profile(df: pd.DataFrame, delays: list[tuple[float, float]], start_s: float) -> dict:
    """Per window after start_s: client data packets per pure server ACK, data-to-ACK delay in ms."""
    out = {}
    for lo, hi in WINDOWS:
        w = df[(df.t >= start_s + lo) & (df.t < start_s + hi)]
        data, acks = int((w.c2s & (w.len > 0)).sum()), int((~w.c2s & (w.len == 0)).sum())
        d = np.array([x for t, x in delays if start_s + lo <= t < start_s + hi]) * 1000
        out[f"{lo}-{hi}s"] = {"data_per_ack": round(data / acks, 3) if acks else None,
                              "delay_ms_p50": round(float(np.median(d)), 2) if len(d) else None,
                              "delay_ms_p90": round(float(np.percentile(d, 90)), 2) if len(d) else None}
    return out


def run_pair(redirect: Path, control: Path, proto: str) -> dict:
    r, c = read_flow(redirect / "a1.pcap", SERVER_PORT[proto]), read_flow(control / "a1.pcap", SERVER_PORT[proto])
    res = r.attrs["timestamp_resolution"]
    done = round(handover_done(redirect) * res)
    c_done = int(c.t_ticks.min()) + done - int(r.t_ticks.min())
    start, c_start = done / res - 0.3, c_done / res - 0.3  # held packets leave just before handover_done is logged
    out = {"redirect": modal_segments(r, done), "control": modal_segments(c, c_done),
           "retrans_redirect": retransmits(r, BULK_FROM_CLIENT[proto], start),
           "retrans_control": retransmits(c, BULK_FROM_CLIENT[proto], c_start)}
    if BULK_FROM_CLIENT[proto]:
        port = SERVER_PORT[proto]
        out["ack_redirect"] = ack_profile(r, ack_delays(redirect / "a1.pcap", port, int(r.cport.iloc[0])), done / res)
        out["ack_control"] = ack_profile(c, ack_delays(control / "a1.pcap", port, int(c.cport.iloc[0])), c_done / res)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--redirect", type=Path, required=True)
    ap.add_argument("--control", type=Path, required=True)
    a = ap.parse_args()
    for run in sorted(p for p in a.redirect.iterdir() if p.is_dir()):
        print(run.name, json.dumps(run_pair(run, a.control / run.name, run.name.split("_")[0])))


if __name__ == "__main__":
    main()
