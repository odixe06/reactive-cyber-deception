"""Derive Exp3 processing trials without changing original generations.

python -m rcd.honeydata.ablation --mode wrappers --source <jsonl> --out <trial jsonl>
python -m rcd.honeydata.ablation --mode residue --source <jsonl> --out <trial jsonl>
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from .generate import load_corpus, load_done
from .processing import clean_wrappers, fill_residue, repair_fields
from .sanitize import sanitize


def derive(source: Path, out: Path, corpus: Path, mode: str) -> dict:
    if source.resolve() == out.resolve():
        raise ValueError("trial output must differ from source")
    docs = {d["doc_id"]: d for d in load_corpus(corpus)}
    if mode in ("fields-repaired", "fields-sentence-style"):
        records = {r["doc_id"]: r for r in map(json.loads, source.open()) if r.get("raw") is not None}
    else:
        records = load_done(source)
    if set(records) != set(docs):
        raise ValueError("source must cover every corpus document exactly")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    out.parent.mkdir(parents=True, exist_ok=True)
    changed = 0
    with out.open("w") as fh:
        for key, rec in sorted(records.items()):
            stats = {}
            if mode in ("fields-repaired", "fields-sentence-style"):
                template, mapping = sanitize(docs[key]["text"], docs[key]["pii"])
                text, stats = repair_fields(rec["raw"], docs[key], template, mapping,
                                             sentence_style=mode == "fields-sentence-style")
            else:
                text = clean_wrappers(rec.get("raw") or rec["output"])
            if mode == "residue":
                _, mapping = sanitize(docs[key]["text"], docs[key]["pii"])
                text = fill_residue(text, docs[key], mapping)
            changed += text != rec["output"]
            new = {**rec, "output": text, "processing": mode, "error": None,
                   "upstream_error": rec.get("error"), "processing_stats": stats,
                   "parent_sha256": digest, "parent_file": str(source)}
            fh.write(json.dumps(new, ensure_ascii=False) + "\n")
    return {"source": str(source), "out": str(out), "mode": mode, "n": len(records), "changed": changed,
            "parent_sha256": digest}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--mode", choices=["wrappers", "residue", "fields-repaired", "fields-sentence-style"], required=True)
    ap.add_argument("--corpus", type=Path, default=Path("data/corpus/docs_v2.jsonl"))
    args = ap.parse_args()
    print(json.dumps(derive(args.source, args.out, args.corpus, args.mode), indent=2))


if __name__ == "__main__":
    main()
