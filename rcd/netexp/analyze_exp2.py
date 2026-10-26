"""Analyse Exp2 runs: Fig. 5 equivalent (attacker latency while the clone is created) and KPI#1/#2.

    python -m rcd.netexp.analyze_exp2 --root results/official/exp2
Reads results/official/exp2/<mode>_r<k>/ (mode = blocking_ack | blocking | async | honeydata) and writes rounds.csv (every round,
every measure and the paper's criteria), aggregate.csv (mean / SD / min / max, pass rates) and fig5.png.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import pandas as pd

from .. import plotstyle
from .aggregate import write as write_aggregate
from .analyze_exp1 import TTL, VICTIM_MAC, stealth

RUN_RE = re.compile(r"^(async|blocking|blocking_ack|honeydata)_r(\d+)$")
MEASURES = ["kpi2_ready_s", "boot_s", "kpi1_rss_mb_peak", "kpi1_overlay_mb", "kpi1_host_cpu_pct_mean_boot",
            "rtt_median", "rtt_max", "rtt_max_during_cloning", "alert_pkt", "handover_pkt", "lost", "rst_seen", "server_retrans"]
CRITERIA = ["alert_at_100", "redirected_at_paper_pkt", "no_loss", "no_rst", "same_ip_mac", "no_extra_hop",
            "size_unchanged", "no_server_retrans"]  # additional diagnostic, not a new paper threshold


def honeydata_check(d: Path) -> dict:
    """Files an attacker finds on the clone vs the victim's real files (asset manifest)."""
    from ..honeydata import metrics as M
    from ..honeydata.sanitize import sanitize
    manifest = Path("lab/images/assets/victim1.json")
    clone_dirs = [p for p in d.glob("clone*_files") if p.is_dir()]
    if not clone_dirs or not manifest.exists():
        return {}
    docs = {x["name"]: x for x in json.loads(manifest.read_text())["docs"]}
    rows = []
    for f in sorted(clone_dirs[0].iterdir()):
        o = docs.get(f.name)
        if o is None:
            continue
        fake = f.read_text()
        _, mapping = sanitize(o["text"], o["pii"])
        rows.append({"FC": M.fc(o["text"], fake), "SS": M.ss(o["text"], fake), "leak": M.leakage(fake, mapping),
                     "identical": fake == o["text"], "residue": M.residue(fake)})
    df = pd.DataFrame(rows)
    return {"hd_files": len(df), "hd_identical": int(df.identical.sum()), "hd_leak": df.leak.mean(),
            "hd_FC": df.FC.mean(), "hd_SS": df.SS.mean(), "hd_residue": int(df.residue.sum())}


def load(d: Path) -> dict:
    rtt = pd.read_csv(d / "rtt_a1.csv")
    rtt = rtt[rtt.i > 0]
    ev = pd.read_csv(d / "controller" / "events.csv")
    get = lambda name: ev[ev.event == name]["t"].astype(float).tolist()  # noqa: E731
    clone = next((json.loads(x)["clone"] for x in ev[ev.event == "clone_ready"]["detail"]), {})
    t_alert, t_req, t_ready, t_done = (get(n)[:1] or [None] for n in ("alert", "clone_requested", "clone_ready", "handover_done"))
    pkt = lambda t: int(rtt[rtt.t_send <= t].i.max()) if t else None  # noqa: E731
    servers = {p.stem.replace("_server", ""): sum(1 for _ in open(p)) for p in d.glob("*_server.csv")}
    return {"rtt": rtt, "alert_pkt": pkt(t_alert[0]), "clone_req_pkt": pkt(t_req[0]), "clone_ready_pkt": pkt(t_ready[0]),
            "handover_pkt": pkt(t_done[0]), "clone": clone, "servers": servers,
            "stealth": stealth(d / "a1.pcap") if (d / "a1.pcap").exists() else {}, "hd": honeydata_check(d)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=Path("results/official/exp2/ack_during_clone"))
    a = ap.parse_args()
    runs = {(m.group(1), int(m.group(2))): load(d) for d in sorted(a.root.iterdir())
            if (m := RUN_RE.match(d.name)) and (d / "meta.json").exists()}
    rows = []
    for (mode, rep), r in runs.items():
        rtt, c = r["rtt"].rtt_ms.astype(float), r["clone"]
        win = r["rtt"][(r["rtt"].i >= (r["clone_req_pkt"] or 0)) & (r["rtt"].i <= (r["handover_pkt"] or 0))].rtt_ms
        rows.append({"mode": mode, "rep": rep, "n": int(rtt.notna().sum()), "lost": int(rtt.isna().sum()),
                     "alert_pkt": r["alert_pkt"], "handover_pkt": r["handover_pkt"],
                     "rtt_median": rtt.median(), "rtt_max": rtt.max(), "rtt_max_during_cloning": win.max(),
                     "kpi2_ready_s": c.get("kpi2_ready_s"), "boot_s": c.get("boot_s"), "overlay_s": c.get("overlay_s"),
                     "kpi1_rss_mb_peak": c.get("kpi1_rss_mb_peak"), "kpi1_overlay_mb": c.get("kpi1_overlay_mb"),
                     "kpi1_host_cpu_pct_mean_boot": c.get("kpi1_host_cpu_pct_mean_boot"),
                     "server_msgs": r["servers"], "server_macs": r["stealth"].get("server_macs"),
                     "server_ttls": r["stealth"].get("server_ttls"), "rst_seen": r["stealth"].get("rst_seen"),
                     "server_retrans": r["stealth"].get("server_retrans"),
                     "llm_s": (c.get("honeydata") or {}).get("llm_s"), "llm": (c.get("honeydata") or {}).get("provider"),
                     **r["hd"]})
        st, row = r["stealth"], rows[-1]
        row.update({
            "alert_at_100": row["alert_pkt"] == 100,
            # §4.3.2 "redirection occurs at packet 100": the honey serves the request after the alerting one
            "redirected_at_paper_pkt": row["handover_pkt"] is not None and row["handover_pkt"] <= 101,
            "no_loss": row["lost"] == 0, "no_rst": row["rst_seen"] == 0,
            "same_ip_mac": st.get("server_macs") == [VICTIM_MAC] and st.get("server_ips") == ["10.0.0.1"],
            "no_extra_hop": st.get("server_ttls") == [TTL],
            "size_unchanged": len(st.get("server_hdr_sizes") or []) == 1,
            "no_server_retrans": st.get("server_retrans") == 0,
        })
    write_aggregate(pd.DataFrame(rows), a.root, ["mode"], MEASURES, CRITERIA)

    plotstyle.apply()
    import matplotlib.pyplot as plt
    modes = sorted({m for m, _ in runs})
    fig, axes = plt.subplots(1, len(modes), figsize=(6 * len(modes), 3.6), squeeze=False)
    for ax, mode in zip(axes[0], modes):
        r = runs[(mode, min(k for m, k in runs if m == mode))]
        x = r["rtt"]
        ax.plot(x.i, x.rtt_ms, color=plotstyle.SERIES[0], label="Attacker latency (victim -> honey)")
        if r["clone_req_pkt"] and r["handover_pkt"]:
            ax.axvspan(r["clone_req_pkt"], r["handover_pkt"], color=plotstyle.SERIES[1], alpha=0.12,
                       label="Clone being instantiated")
            ax.axvline(r["handover_pkt"], color=plotstyle.MARKER, linewidth=1)
            ax.annotate("redirect", (r["handover_pkt"], x.rtt_ms.max()), xytext=(4, -10), textcoords="offset points",
                        color=plotstyle.TEXT2, fontsize=8)
        ax.set_title(f"Exp2 - clone mode '{mode}'", loc="left")
        ax.set_xlabel("Packet (client -> server)")
        ax.set_ylabel("Latency (ms)")
        ax.legend(loc="upper right")
    fig.tight_layout()
    fig.savefig(a.root / "fig5.png", dpi=150)


if __name__ == "__main__":
    main()
