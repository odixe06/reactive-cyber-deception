"""Matched 2x2 packet pacing scout; serial runs, immutable per-run evidence."""
import argparse
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path

from experiments.exp1_spe.run import run_one

ROOT = Path("results/trial/exp1_tls")
ARMS = {
    "packet_baseline": "",
    "single_segment": " --single-segment",
    "packet_return": " --packet-return",
    "single_segment_return": " --single-segment --packet-return",
}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--reps", type=int, default=1)
    args = ap.parse_args()
    for rep in range(1, args.reps + 1):
        # Reverse arm and phase order every second replicate to reduce order bias.
        arms = list(ARMS.items())[::1 if rep % 2 else -1]
        for name, flags in arms:
            root = ROOT / f"{name}_20261027"
            root.mkdir(parents=True, exist_ok=True)
            if not (root / "source_manifest.json").exists():
                sources = [Path(__file__), Path("lab/exp1_tls_proxy.py"), Path("lab/exp1_tls.py"),
                           Path("rcd/netexp/analyze_exp1_tls.py"), Path("experiments/exp1_spe/run.py"),
                           Path("compose.yaml"), *sorted(Path('experiments/exp1_spe/trial/proxy_fast').glob('*.yaml'))]
                snapshot = root / "source"
                snapshot.mkdir(exist_ok=True)
                hashes = {}
                for source in sources:
                    data = source.read_bytes()
                    (snapshot / source.name).write_bytes(data)
                    hashes[str(source)] = hashlib.sha256(data).hexdigest()
                manifest = {"started": time.time(), "git_head": subprocess.check_output(
                    ["git", "rev-parse", "HEAD"], text=True).strip(), "source_sha256": hashes,
                    "kernel": os.uname().release, "parent_affinity": sorted(os.sched_getaffinity(0)),
                    "images": subprocess.check_output(["docker", "image", "inspect", "rcd/lab:dev",
                        "rcd/controller:dev", "rcd/ids:dev", "--format", "{{.Id}}"], text=True).splitlines()}
                (root / "source_manifest.json").write_text(json.dumps(manifest, indent=2))
            phases = [("control", 2 * rep - 1), ("redirect", rep), ("control", 2 * rep)]
            if rep % 2 == 0:
                phases = [phases[1], phases[0], phases[2]]
            for phase, number in phases:
                config = "experiments/exp1_spe/trial/proxy_fast/control.yaml" if phase == "control" else "experiments/exp1_spe/trial/proxy_fast/controller.yaml"
                print(time.strftime("%Y-%m-%d %H:%M:%S"), name, phase, number, flush=True)
                run = run_one("h2", number, 45, root / phase, config,
                    "exp1_tls_proxy.py --fq-source-only --packet-diagnostics" + flags,
                    16, False, False, True)
                if not (run / "meta.json").exists():
                    raise RuntimeError(f"Incomplete run, inspect raw before retry: {run}")
                limits = {}
                for role in ("lab", "controller", "ids"):
                    limits[role] = json.loads(subprocess.check_output(["docker", "inspect", f"rcd-{role}",
                        "--format", '{{json .HostConfig}}'], text=True))
                    limits[role] = {key: limits[role][key] for key in
                        ("CpuPeriod", "CpuQuota", "CpusetCpus", "Memory", "MemorySwap")}
                (run / "resource_limits.json").write_text(json.dumps(limits, indent=2))
                if any(v["Memory"] or v["CpuQuota"] > 0 or v["CpusetCpus"] for v in limits.values()):
                    raise RuntimeError(f"Unexpected resource restriction, retain trial: {run}")
                if phase == "redirect":
                    migration = json.loads((run / "migrate.json").read_text().splitlines()[0])
                    if not migration.get("ok"):
                        raise RuntimeError(f"Backend migration failed: {run}")
    subprocess.run(["docker", "compose", "stop", "lab", "controller", "ids"], check=True)


if __name__ == "__main__":
    main()
