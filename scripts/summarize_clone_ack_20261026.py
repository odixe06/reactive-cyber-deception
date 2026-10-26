"""Report every paired ACK trial, including PCAP retransmission timing and tradeoffs."""
import json
from pathlib import Path

import dpkt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TRIAL = ROOT / "results/trial/exp2/ack_during_clone_20261026"
frames = {mode: pd.read_csv(TRIAL / mode / "rounds.csv").set_index("rep")
          for mode in ["control", "treatment"]}
audits = []
for mode, frame in frames.items():
    for rep in frame.index:
        folder = TRIAL / mode / f"blocking_r{rep}"
        events = pd.read_csv(folder / "controller/events.csv")
        alert = float(events.loc[events.event == "alert", "t"].iloc[0])
        cut = float(events.loc[events.event == "handover_done", "t"].iloc[0])
        seen, duplicates = {}, []
        with (folder / "a1.pcap").open("rb") as fh:
            for stamp, raw in dpkt.pcap.Reader(fh):
                ip = dpkt.ethernet.Ethernet(raw).data
                if not isinstance(ip, dpkt.ip.IP) or ip.src != b"\x0a\x00\x00\x01" or not isinstance(ip.data, dpkt.tcp.TCP):
                    continue
                tcp = ip.data
                if not tcp.data:
                    continue
                if tcp.seq in seen:
                    first_stamp, first_payload = seen[tcp.seq]
                    duplicates.append({"after_first_s": stamp - first_stamp, "after_alert_s": stamp - alert,
                                       "before_handover": stamp < cut, "same_payload": tcp.data == first_payload,
                                       "payload_bytes": len(tcp.data)})
                else:
                    seen[tcp.seq] = (stamp, tcp.data)
        audits.append({"mode": mode, "rep": int(rep), "server_retrans": len(duplicates),
                       "duplicates": duplicates,
                       "forwarded_ack_events": int((events.event == "clone_wait_ack_forwarded").sum())})
checks = ["alert_at_100", "redirected_at_paper_pkt", "no_loss", "no_rst", "same_ip_mac", "no_extra_hop", "size_unchanged"]
summary = {mode: {key: {"mean": float(df[key].mean()), "std": float(df[key].std(ddof=1))}
                  for key in ["kpi2_ready_s", "rtt_max", "kpi1_rss_mb_peak", "server_retrans"]}
           for mode, df in frames.items()}
summary.update(conditions=json.loads((TRIAL / "session/conditions.json").read_text()), pcap_audits=audits,
               all_analyzer_criteria_pass=all(len(df) == 3 and (df.n == 125).all() and df[checks].all().all()
                                              for df in frames.values()),
               note="ACK splitting outside paper. No reduction in cold-boot or blocking-pause claimed. "
                    "No-server-retrans is an additional diagnostic, not a replacement paper metric.")
(TRIAL / "comparison.json").write_text(json.dumps(summary, indent=2))
pd.DataFrame({key: frames["treatment"][key] - frames["control"][key]
              for key in ["kpi2_ready_s", "rtt_max", "kpi1_rss_mb_peak", "server_retrans"]}).to_csv(TRIAL / "paired_deltas.csv")
for row in audits:
    print(row["mode"], row["rep"], "retrans", row["server_retrans"], "ACKevents", row["forwarded_ack_events"])
print("all criteria", summary["all_analyzer_criteria_pass"], "clock", summary["conditions"]["clock_ok"])
