"""Validate pulled scoring IDs/code, import into trials, and report paired means."""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "kaggle"))
from eval_notebook import import_outputs

METRICS = ["FC", "CC_bert_text_idx", "SS_doc", "leak"]


def main() -> None:
    for name in ["qwen3_full_20261026", "constrained_json_20261026"]:
        trial = ROOT / "results/trial/exp3" / name
        job = json.loads((trial / "scoring_build.json").read_text())
        pulled = ROOT / job["output_dir"]
        expected = set(job["expected_doc_ids"])
        for path, digest in job["code_sha256"].items():
            assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest, path
        frames, summaries = {}, {}
        for run in [1, 2]:
            summary = json.loads((pulled / f"run{run}/summary.json").read_text())
            assert summary["primary"]["CC"] == "CC_bert_text_idx"
            assert summary["primary"]["SS"] == "SS_doc"
            assert summary["corpus_size"] == job["require"]
            assert set(summary["models"]) == set(job["models"])
            summaries[run] = summary
            for model in job["models"]:
                frame = pd.read_csv(pulled / f"run{run}/metrics/{model}.csv").set_index("doc_id")
                assert frame.index.is_unique and set(frame.index) == expected
                assert len(frame) == job["require"] and frame[METRICS].notna().all().all()
                assert summary["models"][model]["n"] == job["require"]
                assert summary["models"][model]["coverage"] == 1
                frames[run, model] = frame
        # All summaries/CSVs pass before mutating trial results.
        scored = trial / "scoring"
        for run in [1, 2]:
            dest = scored / f"run{run}"
            dest.mkdir(parents=True, exist_ok=True)
            staged = ROOT / job["build_dir"]
            staged = staged.parent / f"inputs/run{run}/generations"
            assert {p.stem for p in staged.glob("*.jsonl")} == set(job["models"])
            for item in job["provenance"]:
                if item["run"] == run:
                    source = staged / f"{item['model']}.jsonl"
                    assert hashlib.sha256(source.read_bytes()).hexdigest() == item["staged_sha256"]
            shutil.copytree(staged, dest / "generations", dirs_exist_ok=True)
        import_outputs(pulled, scored)
        logs = trial / "scoring_logs"
        logs.mkdir(exist_ok=True)
        for p in pulled.glob("*.log"):
            shutil.copy2(p, logs / p.name)
        if job["require"] == 1000:
            design = ROOT / "results/trial/exp3/fields_sentence_style_20261026/run1/generations/kaggle-vllm__llama-3-8b-instruct__sentence-style.jsonl"
            pilot_ids = {json.loads(line)["doc_id"] for line in design.open()}
            assert len(pilot_ids) == 100
            subsets = {"all_1000": expected, "outside_design_900": expected - pilot_ids}
            assert len(subsets["outside_design_900"]) == 900
            contrasts = [("kaggle-vllm__qwen3-8b", "kaggle-vllm__qwen3-8b__faithful")]
        else:
            subsets = {"paired_pilot_100": expected}
            contrasts = [(f"kaggle-vllm__{m}__constrained", f"kaggle-vllm__{m}")
                         for m in ["llama-3-8b-instruct", "qwen3-8b"]]
        rows, deltas = [], []
        for run in [1, 2]:
            for subset, ids in subsets.items():
                for model in job["models"]:
                    frame = frames[run, model].loc[sorted(ids)]
                    row = dict(run=run, model=model, subset=subset, n=len(frame),
                               **{m: float(frame[m].mean()) for m in METRICS},
                               residue_docs=int((frame.residue > 0).sum()),
                               leak_docs=int((frame.leak > 0).sum()))
                    if len(ids) == job["require"]:
                        row["SS_corpus"] = summaries[run]["models"][model]["SS_corpus"]
                    rows.append(row)
                for method, control in contrasts:
                    delta = frames[run, method].loc[sorted(ids), METRICS] - frames[run, control].loc[sorted(ids), METRICS]
                    deltas.append(dict(run=run, method=method, control=control, subset=subset, n=len(delta),
                                       **{m: float(delta[m].mean()) for m in METRICS}))
        df = pd.DataFrame(rows)
        df.to_csv(trial / "comparison.csv", index=False)
        pd.DataFrame(deltas).to_csv(trial / "paired_deltas.csv", index=False)
        means = df.groupby(["model", "subset"], sort=False)[METRICS + ["residue_docs", "leak_docs"]].mean()
        means.to_csv(trial / "comparison_mean.csv")
        audit = {"all_scored": True, "runs": [1, 2], "require": job["require"],
                 "models": job["models"], "ids": sorted(expected),
                 "note": "All IDs retained. Means of two run means; repeated Faker control is deterministic, "
                         "not two independent generations. Pilot is not full-corpus evidence.",
                 "files_sha256": {str(p.relative_to(pulled)): hashlib.sha256(p.read_bytes()).hexdigest()
                                  for p in sorted(pulled.glob("run*/*/*.csv"))}}
        (trial / "scoring_coverage_audit.json").write_text(json.dumps(audit, indent=2))
        print(name, means.round(6).to_string(), sep="\n", flush=True)


if __name__ == "__main__":
    main()
