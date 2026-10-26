"""Matched TLS scouting trials on native host; every branch gets a repeat control."""
import argparse
from pathlib import Path

from rcd.netexp.run_exp1_tls import run_one


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--reps", type=int, default=1)
parser.add_argument("--branches", nargs="+", default=["duplex_multiplex", "tcp_proxy", "vm_native"])
parser.add_argument("--protos", nargs="+", choices=["ssh", "h2", "mqtt"])
args = parser.parse_args()

for branch in args.branches:
    proxy = branch != "vm_native"
    fq = branch in ("fq_pacing", "fq_source_only")
    pinned = branch == "cpu_affinity"
    serial = branch == "netem_serialization"
    cake = branch == "cake_source_only"
    fast = branch.startswith("dataplane_proxy") or fq or pinned or serial or cake
    script = "exp1_tls_proxy.py" if proxy else "exp1_tls_vm.py --profile basic"
    if pinned:
        script += " --pin-cpu 2"
    if serial:
        script += " --serial-rate"
    if branch == "fq_source_only":
        script += " --fq-source-only"
    if cake:
        script += " --cake-source-only"
    stamp = "20261026" if fq or pinned or serial or cake else "20261025"
    root = Path(f"results/trial/exp1_tls/{branch}_{stamp}")
    protos = ["ssh", "h2", "mqtt"] if branch in ("tcp_proxy", "dataplane_proxy") else ["h2"]
    if args.protos:
        protos = [p for p in protos if p in args.protos]
    if branch == "tcp_proxy_mqtt_compat":
        protos = ["mqtt"]
    for rep in range(1, args.reps + 1):
        for proto in protos:
            seconds = 60 if proto == "mqtt" else 45 if proto == "h2" else 35
            streams, duplex = (4, True) if branch == "duplex_multiplex" or fast else (1, False)
            if branch.endswith("16") or fq or pinned or serial or cake:
                streams = 16
            config = "exp1_tls_proxy_fast.yaml" if fast else "exp1_tls_proxy.yaml" if proxy else "exp1_tls.yaml"
            control = "exp1_tls_proxy_fast_ctrl.yaml" if fast else "exp1_tls_ctrl.yaml"
            phases = [("control", rep, control), ("redirect", rep, config), ("control", rep + 1, control)]
            for phase, k, cfg in phases:
                run = run_one(proto, k, seconds, root / phase, cfg, script, streams, duplex,
                              mqtt_compat=branch == "tcp_proxy_mqtt_compat", fq_pacing=fq)
                if not (run / "meta.json").exists():
                    raise RuntimeError(f"incomplete trial: {run}")
                if phase == "redirect" and not (run / "migrate.json").exists():
                    raise RuntimeError(f"alert did not transfer session: {run}")
