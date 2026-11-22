"""Score generation files with FC/CC/SS (paper Eqs. 1-3) and leakage checks.

Usage:
    python -m rcd.honeydata.evaluate                       # every file in results/official/exp3/generations
    python -m rcd.honeydata.evaluate --gen results/official/exp3/generations/x.jsonl --require 1000
    python -m rcd.honeydata.evaluate --corpus data/corpus/docs_v2.jsonl \
        --gen-dir results/official/exp3/v2/run1/generations --out-dir results/official/exp3/v2/run1
Writes results/official/exp3/metrics/<slug>.csv (per document) and results/official/exp3/summary.json.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from . import metrics as M
from .generate import GEN_DIR, load_corpus
from .sanitize import sanitize

PAPER = {  # Fig. 6
    "Llama3 8B (paper)": {"FC": 0.905, "CC": 0.891, "SS": 0.933},
    "GPT-3.5 (paper)": {"FC": 0.881, "CC": 0.859, "SS": 0.897},
    "Gemini 1.5 Pro (paper)": {"FC": 0.897, "CC": 0.881, "SS": 0.921},
}


SPLITTERS = {"line": M.sentences, "text": M.sentences_text}


def load_pairs(gen: Path, corpus: dict[str, dict]) -> list[tuple[str, dict, str, dict]]:
    recs = {}
    for line in gen.open():
        r = json.loads(line)
        if not r.get("error") and r.get("output") is not None:
            recs[r["doc_id"]] = r  # last successful record wins
    return [(doc_id, corpus[doc_id], r["output"], r) for doc_id, r in sorted(recs.items())]


class EmbeddingCache:
    """Encode every distinct sentence once per embedder (originals are shared by all files)."""

    def __init__(self, embedders: dict[str, M.Embedder]):
        self.embedders, self.vec = embedders, {k: {} for k in embedders}

    def add(self, sentences: set[str]) -> None:
        for name, emb in self.embedders.items():
            todo = sorted(s for s in sentences if s not in self.vec[name])
            for s, v in zip(todo, emb.encode(todo) if todo else []):
                self.vec[name][s] = v

    def get(self, name: str, sentences: list[str]) -> np.ndarray:
        return np.stack([self.vec[name][s] for s in sentences]) if sentences else np.zeros((0, 1))


def score_file(pairs: list, cache: EmbeddingCache) -> tuple[pd.DataFrame, dict]:
    """Per-document metrics (all CC variants) plus corpus-level SS."""
    rows = []
    for doc_id, doc, f, r in pairs:
        o = doc["text"]
        _, mapping = sanitize(o, doc["pii"])
        row = {"doc_id": doc_id, "FC": M.fc(o, f), "SS_doc": M.ss(o, f), "SS_doc_dist": M.ss_distance(o, f),
               "leak": M.leakage(f, mapping), "residue": M.residue(f), "len_ratio": len(f) / len(o),
               "n_sent_o": len(M.sentences(o)), "n_sent_f": len(M.sentences(f)),
               "latency_s": r.get("latency_s"), "finish": r.get("finish", "")}
        for split_name, split in SPLITTERS.items():
            so, sf = split(o), split(f)
            for emb_name in cache.embedders:
                eo, ef = cache.get(emb_name, so), cache.get(emb_name, sf)
                row[f"CC_{emb_name}_{split_name}_idx"] = M.cc_from_embeddings(eo, ef)
                row[f"CC_{emb_name}_{split_name}_best"] = M.cc_best_match(eo, ef)
        rows.append(row)
    po = sum((M.word_dist(d["text"]) for _, d, _, _ in pairs), M.Counter())
    pf = sum((M.word_dist(f) for _, _, f, _ in pairs), M.Counter())
    corpus_jsd = M.jsd(po, pf)
    return pd.DataFrame(rows), {"SS_corpus": 1 - corpus_jsd, "SS_corpus_dist": 1 - corpus_jsd ** 0.5}


# Metric variant reported under the paper's names (docs/deviations.md H6-H7)
PRIMARY = {"FC": "FC", "CC": "CC_bert_text_idx", "SS": "SS_doc", "SS_alt": "SS_corpus"}


def summarize(df: pd.DataFrame, n_corpus: int, corpus_level: dict) -> dict:
    out = {"n": int(len(df)), "coverage": len(df) / n_corpus, **corpus_level}
    keys = ["FC", "SS_doc", "SS_doc_dist", "leak", "len_ratio"] + [c for c in df.columns if c.startswith("CC_")]
    for k in keys:
        v = df[k].to_numpy(float)
        out[k] = {"mean": float(v.mean()), "std": float(v.std(ddof=1)) if len(v) > 1 else 0.0,
                  "ci95": float(1.96 * v.std(ddof=1) / np.sqrt(len(v))) if len(v) > 1 else 0.0}
    out["residue_docs"] = int((df["residue"] > 0).sum())
    out["latency_p50_s"] = float(df["latency_s"].median()) if df["latency_s"].notna().any() else None
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gen", type=Path, nargs="*")
    ap.add_argument("--gen-dir", type=Path, default=GEN_DIR)
    ap.add_argument("--corpus", type=Path, default=Path("data/corpus/docs.jsonl"))
    ap.add_argument("--out-dir", type=Path, default=Path("results/official/exp3"))
    ap.add_argument("--require", type=int, help="fail if a file scores fewer documents than this")
    args = ap.parse_args()
    corpus = {d["doc_id"]: d for d in load_corpus(args.corpus)}
    gens = args.gen or sorted(args.gen_dir.glob("*.jsonl"))
    embedders = {"bert": M.Embedder(M.BERT_MODEL), "minilm": M.Embedder(M.EMBED_MODEL)}
    cache = EmbeddingCache(embedders)
    all_pairs = {g: load_pairs(g, corpus) for g in gens}
    sents = {s for pairs in all_pairs.values() for _, d, f, _ in pairs
             for split in SPLITTERS.values() for s in split(d["text"]) + split(f)}
    print(f"encoding {len(sents)} distinct sentences x {len(embedders)} embedders", flush=True)
    cache.add(sents)
    (args.out_dir / "metrics").mkdir(parents=True, exist_ok=True)
    summary = {"embedders": {k: e.name for k, e in embedders.items()}, "primary": PRIMARY,
               "corpus_size": len(corpus), "models": {}, "paper": PAPER}
    for g in gens:
        df, corpus_level = score_file(all_pairs[g], cache)
        if args.require and len(df) < args.require:
            raise SystemExit(f"{g}: only {len(df)} scored documents (< {args.require})")
        df.to_csv(args.out_dir / "metrics" / f"{g.stem}.csv", index=False)
        s = summarize(df, len(corpus), corpus_level)
        summary["models"][g.stem] = s
        cc = "  ".join(f"{k[3:]}={s[k]['mean']:.3f}" for k in sorted(s) if k.startswith("CC_"))
        print(f"{g.stem:32s} n={s['n']:4d} FC={s['FC']['mean']:.3f} SSdoc={s['SS_doc']['mean']:.3f} "
              f"SScorp={s['SS_corpus']:.3f} leak={s['leak']['mean']:.3f} resid={s['residue_docs']}\n    CC: {cc}")
    (args.out_dir / "summary.json").write_text(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
