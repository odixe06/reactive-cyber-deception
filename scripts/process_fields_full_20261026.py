"""Import full field-generation shards, validate/process all IDs, build GPU scoring bundle.

Run after scripts/kaggle_watch.py has pulled every kernel in experiment.json.
Does not launch a kernel or promote results automatically.
"""
import hashlib
import json
import os
import shutil
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "kaggle"))

from eval_notebook import build
from gen_batch_notebook import import_outputs
from rcd.honeydata.ablation import derive
from rcd.honeydata.generate import load_corpus, load_done
from rcd.honeydata.processing import faker_values, repair_fields
from rcd.honeydata.sanitize import sanitize

STEMS = ["kaggle-vllm__llama-3-8b-instruct", "kaggle-llamacpp__gpt-oss-20b"]
TRIAL = ROOT / "results/trial/exp3/fields_full_20261026"
CORPUS = ROOT / "data/corpus/docs_v2.jsonl"


def main():
    os.chdir(ROOT)
    experiment = json.loads((TRIAL / "experiment.json").read_text())
    if hashlib.file_digest(CORPUS.open("rb"), "sha256").hexdigest() != experiment["corpus_sha256"]:
        raise ValueError("corpus changed since generation was launched")
    for name in ["rcd/honeydata/processing.py", "rcd/honeydata/ablation.py"]:
        if hashlib.file_digest((ROOT / name).open("rb"), "sha256").hexdigest() != experiment["code_sha256"][name]:
            raise ValueError(f"processing changed since trial was declared: {name}")
    docs = load_corpus(CORPUS)
    expected = {doc["doc_id"] for doc in docs}
    assert len(docs) == len(expected) == 1000
    pulled, source_audit, seen = [], [], {}
    for job in experiment["jobs"]:
        folder = ROOT / job["output_dir"]
        k, n = job["shard"]
        mine = {key for key in expected if int(key[1:]) % n == k}
        for run in job.get("runs", [1, 2]):
            path = folder / f"{job['model']}__run{run}.jsonl"
            rows = [json.loads(line) for line in path.open()]
            ids = [row["doc_id"] for row in rows]
            planned = set(job.get("expected_doc_ids", {}).get(str(run), mine))
            if len(ids) != len(planned) or set(ids) != planned or any(row.get("raw") is None for row in rows):
                raise ValueError(f"{path}: incomplete, duplicate or wrong shard IDs/inference")
            group = seen.setdefault((job["model"], run), set())
            if group & set(ids):
                raise ValueError(f"{path}: duplicate IDs across initial/resumed shards")
            group.update(ids)
            source_audit.append({"kernel": job["kernel"], "file": str(path.relative_to(ROOT)),
                                 "n": len(rows), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                                 "finish": dict(Counter(row.get("finish") for row in rows))})
        pulled.append(folder)
    for (model, run), ids in seen.items():
        if ids != expected:
            raise ValueError(f"{model} run {run}: source union misses {len(expected - ids)} IDs")
    (TRIAL / "source_audit.json").write_text(json.dumps(source_audit, indent=2))
    import_outputs(pulled, TRIAL / "raw", "fields-json", CORPUS)
    manifest = []
    for run in [1, 2]:
        for stem in STEMS:
            source = TRIAL / f"raw/run{run}/generations/{stem}__fields-json.jsonl"
            # Validate inference coverage before any fallback or scoring.
            raw = [json.loads(line) for line in source.open()]
            ids = {r["doc_id"] for r in raw if r.get("raw") is not None}
            if ids != expected:
                raise ValueError(f"{source}: missing {len(expected - ids)}, extra {len(ids - expected)} IDs")
            out = TRIAL / f"run{run}/generations/{stem}.jsonl"
            manifest.append(derive(source, out, CORPUS, "fields-sentence-style"))
            records = load_done(out)
            assert set(records) == expected
            stats = [r["processing_stats"] for r in records.values()]
            total = sum(s["total_fields"] for s in stats)
            model = sum(s["model_fields"] for s in stats)
            manifest[-1].update(total_fields=total, model_fields=model, model_fraction=model / total,
                                fallback_fields=total - model,
                                upstream_error_docs=sum(bool(r.get("upstream_error")) for r in records.values()))
            print(stem, run, "n", len(records), "model fraction", round(model / total, 4), flush=True)

    # Deterministic control repeated across run files, as in the original Faker baseline.
    control = []
    for doc in docs:
        template, mapping = sanitize(doc["text"], doc["pii"])
        raw = json.dumps(faker_values(doc, mapping))
        text, stats = repair_fields(raw, doc, template, mapping, sentence_style=True)
        stats.update(model_fields=0, faker_fields=stats["total_fields"], deterministic_control=True)
        control.append({"doc_id": doc["doc_id"], "provider": "baseline:faker", "params": {"seed": "doc_id"},
                        "prompt_version": "faker-sentence-style-v1", "processing": "fields-sentence-style",
                        "output": text, "raw": raw, "error": None, "finish": "deterministic",
                        "latency_s": None, "processing_stats": stats})
    for run in [1, 2]:
        path = TRIAL / f"run{run}/generations/baseline__faker.jsonl"
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in control))
    # Re-score faithful controls on the same runtime/encoders, without regenerating them.
    for run in [1, 2]:
        for stem in STEMS:
            source = ROOT / f"results/official/exp3/v2/run{run}/generations/{stem}.jsonl"
            if set(load_done(source)) != expected:
                raise ValueError(f"{source}: faithful control coverage mismatch")
            out = TRIAL / f"run{run}/generations/{stem}__faithful.jsonl"
            shutil.copyfile(source, out)
            manifest.append({"source": str(source.relative_to(ROOT)), "out": str(out.relative_to(ROOT)),
                             "mode": "faithful-control-unchanged", "n": len(expected),
                             "sha256": hashlib.sha256(source.read_bytes()).hexdigest()})
    (TRIAL / "processing_manifest.json").write_text(json.dumps(
        {"corpus_sha256": hashlib.file_digest(CORPUS.open("rb"), "sha256").hexdigest(),
         "derived": manifest, "faker_control": "1000 deterministic documents repeated in both run files"}, indent=2))
    build("accanniez", [1, 2], [*STEMS, "baseline__faker", *(stem + "__faithful" for stem in STEMS)], CORPUS, TRIAL,
          ROOT / "kaggle/build/eval-fields-full-20261026", 45,
          "rcd-fields-full-sentence-style-eval", "rcd-fields-full-sentence-style-data", 1000)
    print("Processed all documents; scoring bundle built. Review before dataset upload/kernel push.", flush=True)


if __name__ == "__main__":
    main()
