"""P2 artifact gate (2026-10-30, outside the paper): checks honeydata at the deploy sink.

Every file bound for the clone ISO must be named by the asset manifest, be non-empty, fit the
byte budget, carry no unfilled [[TYPE_N]] placeholder or LLM preamble, and contain no known
original sensitive value (literal, case/space-folded, or digit run with separators). Approved
files are pinned by SHA-256; `verify` re-checks the bytes right before the ISO is written.
Known-value matching only: it does not detect unlabelled PII or semantic leaks.
"""
from __future__ import annotations

import hashlib
import re
import unicodedata

from .sanitize import PLACEHOLDER_RE

PREAMBLE_RE = re.compile(r"^\s*(```|(here is|here's|sure[,!]|below is|certainly)\b)", re.I)
SEP = r"[\s\-./()]*"
BYTE_FACTOR, BYTE_FLOOR = 3, 4096   # per file: <= max(3 x original, 4 KiB)


def _fold(s: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", s).casefold()).strip()


def known_value_hits(text: str, values: list[str]) -> list[str]:
    folded, hits = _fold(text), []
    for v in values:
        digits = re.sub(r"\D", "", v)
        if v in text or (_fold(v) and _fold(v) in folded):
            hits.append("literal")
        elif len(digits) >= 7 and re.search(r"(?<!\d)" + SEP.join(digits) + r"(?!\d)", text):
            hits.append("digits")
    return hits


def approve(asset: str, files: dict[str, str], docs: list[dict]) -> dict:
    """-> {approved: bool, files: [{name, sha256, bytes}], rejected: {name: [reasons]}}."""
    by_name = {d["name"]: d for d in docs}
    rejected: dict[str, list[str]] = {}
    seen: set[str] = set()
    for name, text in files.items():
        r = []
        if name not in by_name or "/" in name or "\\" in name or name.startswith(".") or \
                any(unicodedata.category(c).startswith("C") for c in name):
            r.append("unknown_or_unsafe_name")
        if name.lower() in seen:
            r.append("duplicate_name")
        seen.add(name.lower())
        doc = by_name.get(name)
        if not text.strip():
            r.append("empty")
        if doc and len(text.encode()) > max(BYTE_FACTOR * len(doc["text"].encode()), BYTE_FLOOR):
            r.append("oversize")
        if PLACEHOLDER_RE.search(text):
            r.append("placeholder_left")
        if PREAMBLE_RE.search(text):
            r.append("llm_preamble")
        if doc and known_value_hits(text, [p["value"] for p in doc["pii"]]):
            r.append("known_sensitive_value")
        if r:
            rejected[name] = r
    for name in by_name.keys() - files.keys():
        rejected[name] = ["missing"]
    entries = [{"name": n, "sha256": hashlib.sha256(t.encode()).hexdigest(), "bytes": len(t.encode())}
               for n, t in sorted(files.items()) if n not in rejected]
    return {"asset": asset, "approved": not rejected, "files": entries, "rejected": rejected}


def verify(files: dict[str, str], decision: dict) -> list[str]:
    """Names whose bytes changed (or appeared) after approval; empty when the ISO may be written."""
    pinned = {e["name"]: e["sha256"] for e in decision["files"]}
    bad = [n for n, t in files.items() if pinned.get(n) != hashlib.sha256(t.encode()).hexdigest()]
    return sorted(bad + [n for n in pinned if n not in files])
