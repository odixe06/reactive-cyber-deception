"""Select fixed ICMP offered load from no-redirect controller capacity, not Fig4 values.

Thirty sources, 56-byte payload, absolute-deadline senders. First control with
median controller CPU >=80%, actual request PPS >=90% nominal and an alert at
request100 qualifies. Redirect outcomes never enter this selection rule.
"""
import csv
import hashlib
import json
from pathlib import Path
from statistics import mean, median
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from prepare_exp1_author_source import prepare
from run_exp1_rule_probe_20261105 import verify_allocation
from rcd.netexp.run_exp1 import run_one
from rcd.netexp.analyze_exp1_integrity import audit_run


def measurements(run, nominal):
    rtts = list(csv.DictReader((run / "rtt_a1.csv").open()))
    active = [r for r in rtts if int(r["i"]) > 0]
    all_samples = list(csv.DictReader((run / "controller/samples.csv").open()))
    lo = min((float(r["t_send"]) for r in active), default=float(all_samples[0]["t"]))
    hi = max((float(r["t_send"]) + (float(r["rtt_ms"]) / 1000 if r["rtt_ms"] else 10) for r in active),
             default=float(all_samples[-1]["t"]))
    samples = [r for r in all_samples if lo <= float(r["t"]) <= hi] or all_samples
    cpu = [float(r["proc_cpu_pct"]) for r in samples]
    generators = list(run.glob("sat*_paced.json"))
    pps = sum(json.loads(p.read_text())["achieved_send_pps"] for p in generators)
    events = list(csv.DictReader((run / "controller/events.csv").open()))
    alerts = [json.loads(e["detail"])["c2s_pkts"] for e in events if e["event"] == "alert"]
    integrity = audit_run(run)
    return {"cpu_mean": mean(cpu), "cpu_median": median(cpu), "nominal_request_pps": nominal,
            "generator_reports": len(generators), "cpu_scope": "client_window" if active else "all_samples_connect_failed",
            "actual_request_pps": pps, "actual_rate_fraction": pps / nominal,
            "alerts_at_counter": alerts, "integrity": integrity,
            "qualifies_control": median(cpu) >= 80 and len(generators) == 30 and pps >= .9 * nominal and 100 in alerts
                                 and not integrity[0]["pcap_missing_sent_ids"]}


def main():
    prepare()
    out = ROOT / "results/trial/exp1/icmp_capacity_20261105"
    out.mkdir(parents=True, exist_ok=True)
    paths = [Path(__file__).resolve(), ROOT / "controller/rcd_controller/author_baseline.py",
             ROOT / "controller/rcd_controller/author_source_manifest.json", ROOT / "scripts/prepare_exp1_author_source.py",
             ROOT / "compose.yaml", ROOT / "compose.exp1-fixed.yaml", ROOT / "compose.exp1-author.yaml",
             ROOT / "lab/exp1.py", ROOT / "rcd/netexp/run_exp1.py", ROOT / "rcd/netexp/icmp_paced.py",
             ROOT / "rcd/netexp/latency_client.py", ROOT / "rcd/netexp/echo_server.py",
             ROOT / "rcd/netexp/analyze_exp1_integrity.py", ROOT / "scripts/run_exp1_rule_probe_20261105.py",
             ROOT / "ids/rules/exp1_paper_separate.rules", ROOT / "controller/config/exp1.yaml",
             ROOT / "controller/config/exp1_rule_probe.yaml"]
    hashes = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    images = json.loads(subprocess.check_output(["docker", "image", "inspect", "rcd/controller:dev", "rcd/lab:dev", "rcd/ids:dev"], text=True))
    expected = dict(zip(("/rcd-controller", "/rcd-lab", "/rcd-ids"), (i["Id"] for i in images)))
    manifest = {"purpose": "load calibration pilot, not official", "source_hashes": hashes,
                "images": expected, "rates": [300, 600, 1000, 2000, 3000, 6000],
                "sources": 30, "payload": 56, "count": 150, "control_cpu_threshold": 80}
    if (out / "manifest.json").exists() and json.loads((out / "manifest.json").read_text()) != manifest:
        raise RuntimeError("Manifest changed; preserve existing calibration and use new root")
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    for path in paths:
        frozen = out / "source" / path.relative_to(ROOT)
        frozen.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, frozen)
    env = {"COMPOSE_FILE": ":".join(str(ROOT / p) for p in ["compose.yaml", "compose.exp1-fixed.yaml", "compose.exp1-author.yaml"]),
           "IDS_RULES": "/paper-rules/exp1_paper_separate.rules", "CONTROLLER_CPU_QUOTA": "0", "CONTROLLER_MEM": "2g"}
    results, selected = [], None

    def pair(rate, rep):
        current = {}
        for arm in (["control", "redirect"] if rep % 2 else ["redirect", "control"]):
            if any(hashlib.sha256(p.read_bytes()).hexdigest() != hashes[str(p.relative_to(ROOT))] for p in paths):
                raise RuntimeError("Frozen source changed during calibration")
            run = run_one("one", "sat", rep, 150, 30, 30/rate, out / f"pps_{rate}" / arm,
                          extra_env={**env, "RCD_CONFIG": "exp1_rule_probe.yaml" if arm == "control" else "exp1.yaml"},
                          sat_mode="paced", sat_payload=56, capture_drain_s=2.0)
            if not (run / "meta.json").exists():
                raise RuntimeError(f"Incomplete run {run}")
            verify_allocation(run, expected)
            (run / "controller_stdout.txt").write_text(subprocess.check_output(
                ["docker", "logs", "rcd-controller"], stderr=subprocess.STDOUT, text=True))
            stats = measurements(run, rate)
            current[arm] = stats
            results.append({"rate": rate, "rep": rep, "arm": arm, "run": str(run.relative_to(ROOT)), **stats})
            (out / "summary.json").write_text(json.dumps(results, indent=2) + "\n")
            print(json.dumps({k: v for k, v in results[-1].items() if k != "integrity"}), flush=True)
        return current

    for rate in manifest["rates"]:
        if pair(rate, 1)["control"]["qualifies_control"]:
            selected = rate
            break
    if selected:
        for rep in (2, 3):
            pair(selected, rep)
    (out / "selection.json").write_text(json.dumps({"selected_request_pps": selected,
        "rule": "first qualifying no-redirect control; redirect outcomes excluded",
        "confirmation_controls_qualified": sum(r["qualifies_control"] for r in results if r["rate"] == selected and r["arm"] == "control")}, indent=2) + "\n")
    print("LOAD_CALIBRATION_COMPLETE", flush=True)


if __name__ == "__main__":
    main()
