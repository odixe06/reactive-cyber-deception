"""Analyse Exp1 runs: Fig. 4 equivalent (latency / RAM / CPU vs packet) and stealth checks.

    python -m rcd.netexp.analyze_exp1 --root results/exp1
Reads results/exp1/<case>_<env>_r<k>/ and writes results/exp1/summary.csv, summary.json,
fig4_controller.png (controller process) and fig4_host.png (whole machine).
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import dpkt
import numpy as np
import pandas as pd

from .. import plotstyle

CASES = {"one": "1 Attacker", "two": "2 Attackers", "seq": "1 Attacker - 2 Attacks"}
ENVS = {"nosat": "Without saturation", "sat": "Saturated"}
RUN_RE = re.compile(r"^(one|two|seq)_(nosat|sat)_r(\d+)$")


def nearest(samples: pd.DataFrame, t: np.ndarray, cols: list[str]) -> pd.DataFrame:
    idx = np.clip(np.searchsorted(samples["t"].to_numpy(), t), 0, len(samples) - 1)
    return samples.iloc[idx][cols].reset_index(drop=True)


def stealth(pcap: Path, server_ip: str = "10.0.0.1") -> dict:
    """Server->client view of the attacker: addresses, TTL (hops), sizes, RSTs, retransmissions."""
    src_mac, ttl, sizes, rst, seen, retrans, n = set(), set(), [], 0, set(), 0, 0
    with pcap.open("rb") as fh:
        for _, buf in dpkt.pcap.Reader(fh):
            eth = dpkt.ethernet.Ethernet(buf)
            ip = eth.data
            if not isinstance(ip, dpkt.ip.IP) or not isinstance(ip.data, dpkt.tcp.TCP):
                continue
            t = ip.data
            if t.flags & dpkt.tcp.TH_RST:
                rst += 1
            if dpkt.utils.inet_to_str(ip.src) != server_ip:
                continue
            n += 1
            src_mac.add(dpkt.utils.mac_to_str(eth.src))
            ttl.add(ip.ttl)
            if t.data:
                sizes.append(len(buf))
                if t.seq in seen:
                    retrans += 1
                seen.add(t.seq)
    return {"server_pkts": n, "server_macs": sorted(src_mac), "server_ttls": sorted(ttl),
            "data_frame_sizes": sorted(set(sizes)), "rst_seen": rst, "server_retrans": retrans}


def load_run(d: Path) -> dict:
    ctrl = pd.read_csv(d / "controller" / "samples.csv")
    host = pd.read_csv(d / "host_samples.csv") if (d / "host_samples.csv").exists() else None
    ev = pd.read_csv(d / "controller" / "events.csv")
    rtts = {}
    for f in sorted(d.glob("rtt_*.csv")):
        r = pd.read_csv(f)
        r = r[r["i"] > 0]
        t = r["t_send"].to_numpy(float)
        r = pd.concat([r.reset_index(drop=True),
                       nearest(ctrl, t, ["proc_rss_mb", "proc_cpu_pct", "cg_mem_mb", "cg_cpu_pct"])], axis=1)
        if host is not None and len(host):
            r = pd.concat([r, nearest(host, t, ["host_cpu_pct", "host_mem_used_mb"])], axis=1)
        rtts[f.stem.replace("rtt_", "")] = r
    starts = ev[ev.event == "handover_start"]["t"].to_numpy()
    dones = ev[ev.event == "handover_done"]["t"].to_numpy()
    alerts = ev[ev.event == "alert"]
    return {"rtts": rtts, "events": ev, "handover_ms": list(np.round((dones - starts[:len(dones)]) * 1000, 2)),
            "alert_pkts": [json.loads(x).get("c2s_pkts") for x in alerts["detail"]],
            "stealth": {a: stealth(d / f"{a}.pcap") for a in rtts if (d / f"{a}.pcap").exists()},
            "victim_msgs": sum(1 for _ in open(d / "victim.csv")), "honey_msgs": sum(1 for _ in open(d / "honey.csv"))}


def summarize(runs: dict) -> pd.DataFrame:
    rows = []
    for (case, env, rep), r in sorted(runs.items()):
        for att, df in r["rtts"].items():
            rtt = df["rtt_ms"].astype(float)
            base = rtt[(df.i >= 50) & (df.i < 95)].median()
            near = rtt[df.i.isin(list(range(98, 106)) + list(range(198, 206)) if case == "seq" else range(98, 106))]
            st = r["stealth"].get(att, {})
            rows.append({
                "case": case, "env": env, "rep": rep, "attacker": att, "n_msgs": int(rtt.notna().sum()),
                "lost": int(rtt.isna().sum()), "rtt_mean": rtt.mean(), "rtt_min": rtt.min(), "rtt_max": rtt.max(),
                "rtt_base_median": base, "rtt_dev_at_attack": (near - base).abs().max(),
                "ctrl_rss_min": df.proc_rss_mb.min(), "ctrl_rss_max": df.proc_rss_mb.max(),
                "ctrl_cpu_mean": df.proc_cpu_pct.mean(), "ctrl_cpu_max": df.proc_cpu_pct.max(),
                "host_mem_min": df.get("host_mem_used_mb", pd.Series([np.nan])).min(),
                "host_mem_max": df.get("host_mem_used_mb", pd.Series([np.nan])).max(),
                "host_cpu_mean": df.get("host_cpu_pct", pd.Series([np.nan])).mean(),
                "alerts_at_pkt": r["alert_pkts"], "handover_ms": r["handover_ms"],
                "victim_msgs": r["victim_msgs"], "honey_msgs": r["honey_msgs"],
                "server_macs": st.get("server_macs"), "server_ttls": st.get("server_ttls"),
                "rst_seen": st.get("rst_seen"), "server_retrans": st.get("server_retrans"),
                "data_frame_sizes": st.get("data_frame_sizes"),
            })
    return pd.DataFrame(rows)


def figure(runs: dict, out: Path, cols: list[tuple[str, str]]) -> None:
    plotstyle.apply()
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 3, figsize=(12, 6), sharex=True)
    for row, env in enumerate(ENVS):
        for col, (key, label) in enumerate(cols):
            ax = axes[row][col]
            for k, case in enumerate(CASES):
                reps = [r["rtts"]["a1"].set_index("i")[key] for (c, e, _), r in runs.items()
                        if c == case and e == env and "a1" in r["rtts"] and key in r["rtts"]["a1"]]
                if not reps:
                    continue
                y = pd.concat(reps, axis=1).mean(axis=1)
                if "cpu" in key:  # 0.2 s samples of jiffy counters are quantised; smooth for reading
                    y = y.rolling(5, center=True, min_periods=1).mean()
                ax.plot(y.index, y.values, color=plotstyle.SERIES[k], label=CASES[case], linewidth=1.6)
            for x in (100, 200):
                ax.axvline(x, color=plotstyle.MARKER, linewidth=1)
            ax.set_title(f"{ENVS[env]} - {label}", loc="left")
            if row == 1:
                ax.set_xlabel("Packet (client -> server)")
    axes[0][0].legend(loc="upper left")
    fig.text(0.5, 0.005, "Vertical lines: attacks injected at packets 100 and 200 (packet 200 only in the "
             "'1 Attacker - 2 Attacks' case). Mean of 3 runs; CPU smoothed over 5 packets.",
             ha="center", color=plotstyle.TEXT2, fontsize=8)
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(out, dpi=150)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=Path("results/exp1"))
    ap.add_argument("--cpu-fraction", type=float, default=1.0,
                    help="Exp4: CPU quota of the controller (0.30) -> report CPU as %% of the emulated Pi core")
    a = ap.parse_args()
    runs = {}
    for d in sorted(a.root.iterdir()):
        m = RUN_RE.match(d.name)
        if m and (d / "meta.json").exists():
            runs[(m.group(1), m.group(2), int(m.group(3)))] = load_run(d)
    for r in runs.values():
        for df in r["rtts"].values():
            for c in ("proc_cpu_pct", "cg_cpu_pct"):
                df[c] = df[c] / a.cpu_fraction
    df = summarize(runs)
    df.to_csv(a.root / "summary.csv", index=False)
    print(df[["case", "env", "rep", "attacker", "n_msgs", "lost", "rtt_mean", "rtt_dev_at_attack", "ctrl_rss_max",
              "ctrl_cpu_mean", "host_mem_max", "host_cpu_mean", "alerts_at_pkt", "handover_ms", "victim_msgs",
              "honey_msgs", "rst_seen", "server_macs", "server_ttls"]].round(2).to_string(index=False))
    figure(runs, a.root / "fig4_controller.png", [("rtt_ms", "Latency (ms)"), ("proc_rss_mb", "RAM, Ryu process (MB)"),
                                                   ("proc_cpu_pct", "CPU, Ryu process (%)")])
    figure(runs, a.root / "fig4_host.png", [("rtt_ms", "Latency (ms)"), ("host_mem_used_mb", "RAM, whole host (MB)"),
                                             ("host_cpu_pct", "CPU, whole host (%)")])


if __name__ == "__main__":
    main()
