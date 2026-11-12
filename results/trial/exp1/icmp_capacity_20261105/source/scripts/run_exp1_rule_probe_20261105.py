"""Live Snort rule calibration; never reports this as a redirection baseline.

Two simultaneous plaintext clients, 250 request/replies each, no artificial sleep.
Paired alternating order. Packet in IDS alert is mapped to attacker capture,
instead of trusting the controller's counter when delivery of alerts is delayed.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import dpkt
from rcd.netexp.run_exp1 import run_one


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def summarize(run, arm, rep):
    indices = {}
    for attacker in ("a1", "a2"):
        seen = {}
        with (run / f"{attacker}.pcap").open("rb") as fh:
            for _, data in dpkt.pcap.Reader(fh):
                ip = dpkt.ethernet.Ethernet(data).data
                if not isinstance(ip, dpkt.ip.IP) or not isinstance(ip.data, dpkt.tcp.TCP):
                    continue
                tcp = ip.data
                if tcp.dport == 11111 and tcp.data and tcp.flags & 0x18 == 0x18:
                    seen.setdefault(tcp.seq, len(seen) + 1)
        indices[attacker] = seen
    alerts = {"a1": [], "a2": []}
    unmatched = 0
    with (run / "controller/events.csv").open() as fh:
        for event in csv.DictReader(fh):
            if event["event"] != "alert":
                continue
            attacker = "a1" if "'10.0.0.3'" in event["flow"] else "a2" if "'10.0.0.4'" in event["flow"] else None
            detail = json.loads(event["detail"])
            ordinal = indices.get(attacker, {}).get(detail["alert_seq"])
            if ordinal is None:
                unmatched += 1
            elif attacker:
                alerts[attacker].append(ordinal)
    return {"arm": arm, "rep": rep, "run": str(run.relative_to(ROOT)),
            "alerts": alerts, "captured_requests": {k: len(v) for k, v in indices.items()},
            "unmatched_alerts": unmatched,
            "matches_paper_schedule": unmatched == 0 and all(v == [100, 200] for v in alerts.values())}


def verify_allocation(run, expected_images):
    records = json.loads(subprocess.check_output(["docker", "inspect", "rcd-controller", "rcd-lab", "rcd-ids"], text=True))
    expected = {"/rcd-controller": ("2", 2 * 2**30), "/rcd-lab": ("4-7", 6 * 2**30), "/rcd-ids": ("4-7", 2**30)}
    actual = {r["Name"]: {"cpuset": r["HostConfig"]["CpusetCpus"], "memory": r["HostConfig"]["Memory"],
                           "image": r["Image"]} for r in records}
    (run / "allocation.json").write_text(json.dumps(actual, indent=2) + "\n")
    if any((actual[k]["cpuset"], actual[k]["memory"]) != value for k, value in expected.items()):
        raise RuntimeError(f"Resource allocation changed: {actual}")
    if any(actual[k]["image"] != value for k, value in expected_images.items()):
        raise RuntimeError(f"Container image changed: {actual}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--reps", type=int, default=20)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    paths = [Path(__file__).resolve(), ROOT / "compose.exp1-fixed.yaml",
             ROOT / "compose.yaml", ROOT / "controller/config/exp1_rule_probe.yaml",
             ROOT / "ids/rules/exp1_paper_shared.rules", ROOT / "ids/rules/exp1_paper_separate.rules",
             ROOT / "lab/exp1.py", ROOT / "rcd/netexp/run_exp1.py",
             ROOT / "rcd/netexp/latency_client.py", ROOT / "rcd/netexp/echo_server.py"]
    images = json.loads(subprocess.check_output(["docker", "image", "inspect",
                        "rcd/controller:dev", "rcd/lab:dev", "rcd/ids:dev"], text=True))
    expected_images = dict(zip(("/rcd-controller", "/rcd-lab", "/rcd-ids"), (i["Id"] for i in images)))
    manifest = {"purpose": "detector calibration only; no redirection", "reps": args.reps,
                "files": {str(p.relative_to(ROOT)): digest(p) for p in paths},
                "images": {i["RepoTags"][0]: i["Id"] for i in images},
                "allocation": {"controller": ["2", "2GiB"], "lab": ["4-7", "6GiB"], "ids": ["4-7", "1GiB"]}}
    target = out / "manifest.json"
    if target.exists() and json.loads(target.read_text()) != manifest:
        raise RuntimeError("Manifest changed; use a new output directory")
    target.write_text(json.dumps(manifest, indent=2) + "\n")
    for path in paths:
        frozen = out / "source" / path.relative_to(ROOT)
        frozen.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, frozen)
    env = {"COMPOSE_FILE": f"{ROOT / 'compose.yaml'}:{ROOT / 'compose.exp1-fixed.yaml'}",
           "RCD_CONFIG": "exp1_rule_probe.yaml", "CONTROLLER_CPU_QUOTA": "0", "CONTROLLER_MEM": "2g"}
    rows = []
    for rep in range(1, args.reps + 1):
        arms = ["shared", "separate"] if rep % 2 else ["separate", "shared"]
        for arm in arms:
            if any(digest(p) != manifest["files"][str(p.relative_to(ROOT))] for p in paths):
                raise RuntimeError("Frozen source changed during campaign")
            run = run_one("two", "nosat", rep, 250, 0, .01, out / arm,
                          extra_env={**env, "IDS_RULES": f"/paper-rules/exp1_paper_{arm}.rules"}, capture_drain_s=2.0)
            if not (run / "meta.json").exists():
                raise RuntimeError(f"Run failed: {run}; preserve logs before retry")
            verify_allocation(run, expected_images)
            row = summarize(run, arm, rep)
            if row["unmatched_alerts"] or any(n != 250 for n in row["captured_requests"].values()):
                raise RuntimeError(f"Incomplete capture: {row}")
            rows.append(row)
            (out / "summary.json").write_text(json.dumps(rows, indent=2) + "\n")
            print(json.dumps(row), flush=True)
    print("RULE_PROBE_COMPLETE", flush=True)


if __name__ == "__main__":
    main()
