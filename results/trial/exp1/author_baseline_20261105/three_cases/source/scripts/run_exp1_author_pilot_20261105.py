"""Three-case plaintext pilot of the paper adapter using pinned author code."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from prepare_exp1_author_source import prepare
from rcd.netexp.run_exp1 import run_one
from run_exp1_rule_probe_20261105 import verify_allocation
import subprocess


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cases", nargs="+", default=["one", "two", "seq"])
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    prepare()
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    paths = [Path(__file__).resolve(), ROOT / "controller/rcd_controller/author_baseline.py",
             ROOT / "controller/rcd_controller/author_source_manifest.json", ROOT / "scripts/prepare_exp1_author_source.py",
             ROOT / "compose.yaml", ROOT / "compose.exp1-fixed.yaml", ROOT / "compose.exp1-author.yaml",
             ROOT / "lab/exp1.py", ROOT / "rcd/netexp/run_exp1.py", ROOT / "rcd/netexp/latency_client.py",
             ROOT / "rcd/netexp/echo_server.py", ROOT / "ids/rules/exp1_paper_separate.rules",
             ROOT / "controller/config/exp1.yaml", ROOT / "controller/config/exp1_seq.yaml"]
    hashes = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    images = json.loads(subprocess.check_output(["docker", "image", "inspect", "rcd/controller:dev", "rcd/lab:dev", "rcd/ids:dev"], text=True))
    expected = dict(zip(("/rcd-controller", "/rcd-lab", "/rcd-ids"), (i["Id"] for i in images)))
    manifest = {"purpose": "author-derived baseline pilot; not official20/cell", "cases": a.cases,
                "source_hashes": hashes, "images": expected}
    if (out / "manifest.json").exists() and json.loads((out / "manifest.json").read_text()) != manifest:
        raise RuntimeError("Pilot manifest changed; use new output root")
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    for path in paths:
        frozen = out / "source" / path.relative_to(ROOT)
        frozen.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, frozen)
    env = {"COMPOSE_FILE": ":".join(str(ROOT / p) for p in ["compose.yaml", "compose.exp1-fixed.yaml", "compose.exp1-author.yaml"]),
           "IDS_RULES": "/paper-rules/exp1_paper_separate.rules", "CONTROLLER_CPU_QUOTA": "0", "CONTROLLER_MEM": "2g"}
    for case in a.cases:
        if any(hashlib.sha256(p.read_bytes()).hexdigest() != hashes[str(p.relative_to(ROOT))] for p in paths):
            raise RuntimeError("Pilot source changed during execution")
        run = run_one(case, "nosat", 1, 250, 0, .01, out, extra_env=env, capture_drain_s=2.0)
        if not (run / "meta.json").exists():
            raise RuntimeError(f"Pilot failed; inspect {run}")
        verify_allocation(run, expected)
        logs = subprocess.check_output(["docker", "logs", "rcd-controller"], stderr=subprocess.STDOUT, text=True)
        (run / "controller_stdout.txt").write_text(logs)
    subprocess.run([sys.executable, "-m", "rcd.netexp.analyze_exp1", "--root", str(out)], cwd=ROOT, check=True)
    print("AUTHOR_PILOT_COMPLETE", flush=True)


if __name__ == "__main__":
    main()
