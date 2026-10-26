"""Audit ICMP learned/proactive forwarding, cgroup costs and mirror PCAP coverage."""
import json
import re
from pathlib import Path

import dpkt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TRIAL = ROOT / "results/trial/exp4/reactive_icmp_cache_20261026"
rows = []
for mode in ["control", "proactive", "treatment"]:
    rounds = pd.read_csv(TRIAL / mode / "rounds.csv").set_index("rep")
    for rep in range(1, 4):
        folder = TRIAL / mode / f"one_sat_r{rep}"
        row = dict(mode=mode, rep=rep, **rounds.loc[rep].to_dict())
        scopes = pd.read_csv(folder / "scope_samples.csv")
        costs = {}
        for role, data in scopes.groupby("role"):
            data = data.sort_values("t")
            first, last = data.iloc[0], data.iloc[-1]
            duration = last.t - first.t
            periods = last.nr_periods - first.nr_periods
            costs[role] = {
                "duration_s": float(duration),
                "cpu_one_core_pct": float((last.usage_usec - first.usage_usec) / duration / 10000),
                "throttled_period_pct": float(100 * (last.nr_throttled - first.nr_throttled) / periods) if periods else None,
                "memory_peak_mib": float(data.memory_current.max() / 2**20),
            }
        row["scopes"] = costs
        pings = []
        for source in sorted(folder.glob("sat*_ping.txt")):
            text = source.read_text()
            match = re.search(r"(\d+) packets transmitted, (\d+) received,.*time (\d+)ms", text)
            if match:
                sent, received, ms = map(int, match.groups())
                pings.append({"host": source.stem, "sent": sent, "received": received,
                              "duration_s": ms / 1000, "sent_per_s": sent / (ms / 1000)})
        row["pings"] = pings
        row["actual_echo_sent_per_s_sum"] = sum(p["sent_per_s"] for p in pings)
        row["echo_reply_fraction"] = sum(p["received"] for p in pings) / sum(p["sent"] for p in pings)
        flows = (folder / "flows.txt").read_text().splitlines()
        icmp = [f for f in flows if "icmp" in f and re.search(r"actions=.*(?:output:)?4(?:,|$)", f)]
        row["icmp_ovs_flows"] = len(icmp)
        row["icmp_ovs_flow_packets"] = sum(int(re.search(r"n_packets=(\d+)", f).group(1)) for f in icmp)
        packets = 0
        for pcap in (folder / "pcap").glob("*.pcap"):
            with pcap.open("rb") as fh:
                for _, buf in dpkt.pcap.Reader(fh):
                    ip = dpkt.ethernet.Ethernet(buf).data
                    packets += isinstance(ip, dpkt.ip.IP) and ip.p == 1
        row["collector_icmp_packets"] = packets
        row["daq_drop_known"] = False  # quiet Snort does not emit SIGUSR1 counters in this cohort
        rows.append(row)
out = {"note": "CPU percent per host core; lab includes generators/victim/OVS userspace, not Pi-only cost. "
               "Baseline known ICMP not mirrored; offload adds IDS visibility. PCAP is collector evidence, "
               "not proof Snort analyzed every frame. No DAQ counters emitted: do not infer zero drops.",
       "conditions": json.loads((TRIAL / "session/conditions.json").read_text()), "runs": rows}
(TRIAL / "resource_and_mirror_audit.json").write_text(json.dumps(out, indent=2))
for row in rows:
    print(row["mode"], row["rep"], "RTT", row["rtt_mean"], "echo/s", round(row["actual_echo_sent_per_s_sum"], 1),
          "collector/flow", row["collector_icmp_packets"], row["icmp_ovs_flow_packets"],
          "coreCPU", {r: round(s["cpu_one_core_pct"], 2) for r, s in row["scopes"].items()})
