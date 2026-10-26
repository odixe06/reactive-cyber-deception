"""Bundle completed Qwen/full and constrained/paired outputs; never generate or push."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "kaggle"))
from eval_notebook import build
from rcd.honeydata.generate import load_done

OWNER = "accanniez"
OFFICIAL = ROOT / "results/official/exp3/fields_sentence_style"
QWEN = ROOT / "results/trial/exp3/qwen3_full_20261026"
PILOT = ROOT / "results/trial/exp3/constrained_json_20261026"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    for trial, slug, corpus, require, budget in [
        (QWEN, "rcd-qwen3-full-eval-20261026", ROOT / "data/corpus/docs_v2.jsonl", 1000, 35),
        (PILOT, "rcd-constrained-eval-20261026", PILOT / "corpus_selected.jsonl", 100, 20),
    ]:
        manifest_path = trial / "scoring_build.json"
        if manifest_path.exists():
            raise RuntimeError(f"Refusing to overwrite existing scoring build: {manifest_path}")
        out = ROOT / "kaggle/build" / slug
        staged = out / "inputs"
        expected = {json.loads(line)["doc_id"] for line in corpus.open()}
        assert len(expected) == require
        provenance = []
        models = set()
        for run in [1, 2]:
            sources = {p.stem: p for p in (OFFICIAL / f"run{run}/generations").glob("*.jsonl")}
            sources.update({p.stem: p for p in (QWEN / f"run{run}/generations").glob("*.jsonl")})
            assert len(sources) == 7, sources
            if trial == PILOT:
                for p in (PILOT / f"run{run}/generations").glob("*.jsonl"):
                    sources[p.stem + "__constrained"] = p
                assert len(sources) == 9, sources
            dest = staged / f"run{run}/generations"
            dest.mkdir(parents=True, exist_ok=True)
            for stem, source in sorted(sources.items()):
                records = load_done(source)
                assert expected <= set(records), source
                target = dest / f"{stem}.jsonl"
                if require == 1000:
                    assert set(records) == expected, source
                    shutil.copy2(source, target)
                else:
                    target.write_text("".join(json.dumps(records[k], ensure_ascii=False) + "\n"
                                              for k in sorted(expected)))
                assert set(load_done(target)) == expected
                models.add(stem)
                provenance.append({"run": run, "model": stem, "n": require,
                                   "source": str(source.relative_to(ROOT)), "source_sha256": sha(source),
                                   "staged_sha256": sha(target)})
        build(OWNER, [1, 2], sorted(models), corpus, staged, out, budget,
              slug=slug, dataset_slug=slug.replace("-eval-", "-scores-data-"), require=require)
        notebook = json.loads((out / "kernel/notebook.ipynb").read_text())
        for i, cell in enumerate(notebook["cells"]):
            compile("".join(cell["source"]), f"cell{i}", "exec")
        metadata = json.loads((out / "kernel/kernel-metadata.json").read_text())
        assert metadata["is_private"] and metadata["machine_shape"] == "NvidiaTeslaT4"
        source = "\n".join("".join(c["source"]) for c in notebook["cells"])
        assert "BUDGET_S" in source and "GUARD stop" in source
        manifest = {
            "built_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "kernel": metadata["id"], "dataset": metadata["dataset_sources"][0],
            "build_dir": str((out / "kernel").relative_to(ROOT)),
            "dataset_dir": str((out / "dataset").relative_to(ROOT)),
            "output_dir": f"kaggle/out/{slug}", "require": require,
            "budget_min": budget, "runs": [1, 2], "models": sorted(models),
            "corpus": str(corpus.relative_to(ROOT)), "corpus_sha256": sha(corpus),
            "expected_doc_ids": sorted(expected), "provenance": provenance,
            "bundle_sha256": sha(out / "dataset/bundle.tar.gz"),
            "notebook_sha256": sha(out / "kernel/notebook.ipynb"),
            "code_sha256": {str(p.relative_to(ROOT)): sha(p)
                            for p in sorted((ROOT / "rcd/honeydata").glob("*.py"))},
            "head_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
            "status": "BUILT_NOT_PUSHED", "promotion": "none",
            "method": "Frozen output scoring only; paired exact IDs, unchanged evaluator/encoders/processing. "
                      "Pilot uses selected 100 IDs, never substitutes for full. Faker control deterministic.",
        }
        manifest_path.write_text(json.dumps(manifest, indent=2))
        print(manifest["kernel"], "coverage and notebook checks passed", flush=True)


if __name__ == "__main__":
    main()
