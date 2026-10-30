"""Score P6b online (2026-10-30): decisions per arm, online r vs r recomputed from front.pcap, rollback effects.

Per run: monitor.json decision; r recomputed offline with the same alert/done on the saved front.pcap (must be
equal: same statistic, live vs file capture); client exit; RST seen by the attacker; after a rollback, packets on
the victim backend (h1.pcap) and none left on the honey (h2.pcap).
"""
import json
from pathlib import Path

from rcd.netexp.analyze_exp1_tls import read_flow
from rcd.netexp.stealth_monitor import PcapStream, ratio

ROOT = Path("results/trial/exp1_tls/p6b_online_20261030")
ARMS = ["control", "redirect", "redirect_sw5", "redirect_net50"]


def times_after(pcap, t_ns):
    s = PcapStream(pcap.open("rb"), 8443)
    s.run()
    return sum(x > t_ns for v in s.s2c.values() for x in v) + sum(x > t_ns for v in s.c2s_data.values() for x in v)


def main():
    rows, summary = [], {}
    for arm in ARMS:
        for run in sorted((ROOT / arm).glob("h2_r?")):
            m = json.loads((run / "monitor.json").read_text())
            s = PcapStream((run / "front.pcap").open("rb"), 8443)
            s.run()
            again = ratio(s.main_flow()[0], m["alert_ns"], m["done_ns"], 20 * 10**9, jitter=m["jitter_us"] * 1000,
                          seed=int(m["jitter_us"] * 1000))
            a1 = read_flow(run / "a1.pcap", 8443)
            row = {"arm": arm, "run": run.name, "event": m["event"], "r": m["r"], "windows": m["windows"],
                   "alarm": m["alarm"], "r_from_file": again["r"], "decision_after_done_s": m["decision_after_done_s"],
                   "client_exit": json.loads((run / "meta.json").read_text())["client_exit"],
                   "rst_at_attacker": int(((a1["flags"] & 0x04) > 0).sum())}
            if "rollback" in m:
                t = m["rollback"]["t_ns"]
                row.update(rollback_ok=m["rollback"]["ok"], rollback_wall_s=m["rollback"]["wall_s"],
                           victim_pkts_after=times_after(run / "h1.pcap", t), honey_pkts_after=times_after(run / "h2.pcap", t + 10**9))
            rows.append(row)
            print(row, flush=True)
        arm_rows = [r for r in rows if r["arm"] == arm]
        summary[arm] = {"runs": len(arm_rows), "alarms": sum(r["alarm"] for r in arm_rows),
                        "rollbacks_ok": sum(bool(r.get("rollback_ok")) for r in arm_rows),
                        "r": [r["r"] for r in arm_rows],
                        "online_equals_file": all(r["r"] == r["r_from_file"] for r in arm_rows),
                        "client_exit_0": sum(r["client_exit"] == 0 for r in arm_rows),
                        "rst_at_attacker": sum(r["rst_at_attacker"] for r in arm_rows)}
    (ROOT / "score.json").write_text(json.dumps({"summary": summary, "runs": rows}, indent=1) + "\n")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
