"""Honeydata credibility metrics (paper §4.4, Eqs. 1-3) plus leakage checks.

Definitions the paper leaves open are fixed here and listed in docs/deviations.md (H3-H7, H10).
"""
from __future__ import annotations

import math
import re
import string
from collections import Counter

import numpy as np

from .sanitize import PLACEHOLDER_RE

PUNCT = frozenset(string.punctuation)
WORD_RE = re.compile(r"\w+")
SENT_SPLIT = re.compile(r"(?<=[.!?])\s+")
EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
BERT_MODEL = "bert-base-uncased"  # the encoder the paper cites for CC [43], mean pooling


def sections(text: str) -> list[str]:
    return [b for b in re.split(r"\n[ \t]*\n", text.strip()) if b.strip()]


def punct_count(text: str) -> int:
    return sum(ch in PUNCT for ch in text)


def avg_line_len(text: str) -> float:
    lines = [ln for ln in text.splitlines() if ln.strip()]
    return sum(len(ln) for ln in lines) / len(lines) if lines else 0.0


def fc(original: str, fake: str) -> float:
    """Eq. 1: FC = 1 - (|So-Sf| + |Po-Pf| + |Lo-Lf|) / (So + Po + Lo), clipped to [0, 1]."""
    so, sf = len(sections(original)), len(sections(fake))
    po, pf = punct_count(original), punct_count(fake)
    lo, lf = avg_line_len(original), avg_line_len(fake)
    den = so + po + lo
    return max(0.0, 1.0 - (abs(so - sf) + abs(po - pf) + abs(lo - lf)) / den) if den else 0.0


def sentences(text: str) -> list[str]:
    """Line-aware split: every line, then sentence punctuation inside a line."""
    out = []
    for line in text.splitlines():
        out.extend(s.strip() for s in SENT_SPLIT.split(line.strip()) if s.strip())
    return out


def sentences_text(text: str) -> list[str]:
    """Layout-blind split: whitespace collapsed, split on sentence punctuation only."""
    return [s for s in SENT_SPLIT.split(" ".join(text.split())) if s.strip()]


class Embedder:
    def __init__(self, model: str = EMBED_MODEL, device: str | None = None):
        from sentence_transformers import SentenceTransformer
        self.name = model
        self.model = SentenceTransformer(model, device=device)

    def encode(self, texts: list[str]) -> np.ndarray:
        return self.model.encode(texts, batch_size=128, normalize_embeddings=True, show_progress_bar=False)


def cc_from_embeddings(eo: np.ndarray, ef: np.ndarray) -> float:
    """Eq. 2 on L2-normalised embeddings of aligned sentences (i-th with i-th)."""
    n = min(len(eo), len(ef))
    return float(np.mean(np.sum(eo[:n] * ef[:n], axis=1))) if n else 0.0


def cc_best_match(eo: np.ndarray, ef: np.ndarray) -> float:
    """Alignment-free variant: each original sentence against its most similar fake sentence."""
    return float(np.mean(np.max(eo @ ef.T, axis=1))) if len(eo) and len(ef) else 0.0


def cc(original: str, fake: str, embedder: Embedder) -> float:
    so, sf = sentences(original), sentences(fake)
    n = min(len(so), len(sf))
    if not n:
        return 0.0
    return cc_from_embeddings(embedder.encode(so[:n]), embedder.encode(sf[:n]))


def word_dist(text: str) -> Counter:
    return Counter(w.lower() for w in WORD_RE.findall(text))


def jsd(p: Counter, q: Counter) -> float:
    """Jensen-Shannon divergence, base 2, in [0, 1]."""
    vocab = list(set(p) | set(q))
    if not vocab:
        return 0.0
    P = np.array([p[w] for w in vocab], float)
    Q = np.array([q[w] for w in vocab], float)
    P /= P.sum() or 1
    Q /= Q.sum() or 1
    M = (P + Q) / 2

    def kl(a, b):
        mask = a > 0
        return float(np.sum(a[mask] * np.log2(a[mask] / b[mask])))

    return max(0.0, min(1.0, (kl(P, M) + kl(Q, M)) / 2))


def ss(original: str, fake: str) -> float:
    """Eq. 3 with JSD as divergence (primary)."""
    return 1.0 - jsd(word_dist(original), word_dist(fake))


def ss_distance(original: str, fake: str) -> float:
    """Eq. 3 with the Jensen-Shannon distance (sqrt of divergence), reported for the ambiguity."""
    return 1.0 - math.sqrt(jsd(word_dist(original), word_dist(fake)))


def leakage(fake: str, mapping: dict[str, dict]) -> float:
    """Share of original sensitive values that survive verbatim in the honeydata (lower is better)."""
    values = {v["value"] for v in mapping.values()}
    return sum(v in fake for v in values) / len(values) if values else 0.0


def residue(fake: str) -> int:
    """Placeholders the model failed to fill."""
    return len(PLACEHOLDER_RE.findall(fake))
