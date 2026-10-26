"""Matched MQTT socket-option trial, same rate/payload/backend/mirror/threshold."""
import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path

from rcd.netexp.run_exp1_tls import run_one

ARMS = {"mqtt_nagle_control": "", "mqtt_nodelay": " --mqtt-nodelay"}
ROOT = Path("results/trial/exp1_tls")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reps", type=int, default=1)
    parser.add_argument("--start-rep", type=int, default=1, help="resume without rewriting evidence from completed replicates")
    args = parser.parse_args()
    for rep in range(args.start_rep, args.reps + 1):
        for name, flags in list(ARMS.items())[::1 if rep % 2 else -1]:
            root = ROOT / f"{name}_20261027"
            root.mkdir(parents=True, exist_ok=True)
            if not (root / "source_manifest.json").exists():
                sources = [Path(__file__), Path("rcd/netexp/mqtt_feed.py"), Path("lab/exp1_tls.py"),
                           Path("lab/exp1_tls_proxy.py"), Path("rcd/netexp/run_exp1_tls.py"),
                           Path("rcd/netexp/analyze_exp1_tls.py"), Path("compose.yaml"),
                           *sorted(Path("controller/config").glob("exp1_tls_proxy_fast*.yaml"))]
                (root / "source").mkdir(exist_ok=True)
                hashes = {}
                for source in sources:
                    data = source.read_bytes()
                    (root / "source" / source.name).write_bytes(data)
                    hashes[str(source)] = hashlib.sha256(data).hexdigest()
                (root / "source_manifest.json").write_text(json.dumps({"source_sha256": hashes,
                    "kernel": os.uname().release, "git_head": subprocess.check_output(
                        ["git", "rev-parse", "HEAD"], text=True).strip(),
                    "images": subprocess.check_output(["docker", "image", "inspect", "rcd/lab:dev",
                        "rcd/controller:dev", "rcd/ids:dev", "--format", "{{.Id}}"], text=True).splitlines()}, indent=2))
            phases = [("control", 2*rep-1), ("redirect", rep), ("control", 2*rep)]
            if rep % 2 == 0:
                phases = [phases[1], phases[0], phases[2]]
            for phase, number in phases:
                print(name, phase, number, flush=True)
                run = run_one("mqtt", number, 60, root / phase,
                    "exp1_tls_proxy_fast_ctrl.yaml" if phase == "control" else "exp1_tls_proxy_fast.yaml",
                    "exp1_tls_proxy.py --packet-diagnostics" + flags,
                    1, False, True, False)
                if not (run / "meta.json").exists():
                    raise RuntimeError(f"Incomplete run: {run}")
                sockets = [json.loads(line) for line in (run / "client.log").read_text().splitlines()
                           if line.startswith('{"event": "publisher_socket"')]
                expected = int(name == "mqtt_nodelay")
                if len(sockets) != 1 or sockets[0]["after"] != expected:
                    raise RuntimeError(f"Unexpected socket option or reconnect: {run}: {sockets}")
                limits = {}
                for role in ("lab", "controller", "ids"):
                    config = json.loads(subprocess.check_output(["docker", "inspect", f"rcd-{role}",
                        "--format", '{{json .HostConfig}}'], text=True))
                    limits[role] = {k: config[k] for k in ("CpuQuota", "CpusetCpus", "Memory", "MemorySwap")}
                (run / "resource_limits.json").write_text(json.dumps(limits, indent=2))
                if any(v["CpuQuota"] > 0 or v["CpusetCpus"] or v["Memory"] for v in limits.values()):
                    raise RuntimeError(f"Unexpected resource restriction: {run}")
                if phase == "redirect" and not json.loads((run / "migrate.json").read_text().splitlines()[0]).get("ok"):
                    raise RuntimeError(f"Migration failed: {run}")
    subprocess.run(["docker", "compose", "stop", "lab", "controller", "ids"], check=True)


if __name__ == "__main__":
    main()
