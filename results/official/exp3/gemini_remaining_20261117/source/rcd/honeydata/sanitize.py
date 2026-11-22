"""Reference-based generation input (paper §3.3): replace sensitive values with typed placeholders.

The same entity (value, or its dot-stripped variant) maps to the same placeholder, so the
model can keep the document internally coherent without ever seeing the real value.
"""
from __future__ import annotations

import re

PLACEHOLDER_RE = re.compile(r"\[\[([A-Z_]+)_(\d+)\]\]")


def _key(value: str) -> str:
    return value.replace(".", "")


def sanitize(text: str, pii: list[dict]) -> tuple[str, dict[str, dict]]:
    """Return (template, mapping placeholder -> {type, value})."""
    names: dict[str, str] = {}          # entity key -> placeholder
    counters: dict[str, int] = {}
    mapping: dict[str, dict] = {}
    for p in pii:
        k = _key(p["value"])
        if k not in names:
            counters[p["type"]] = counters.get(p["type"], 0) + 1
            ph = f"[[{p['type']}_{counters[p['type']]}]]"
            names[k] = ph
            mapping[ph] = {"type": p["type"], "value": p["value"]}

    spans = []
    for p in sorted(pii, key=lambda p: -len(p["value"])):
        v = p["value"]
        start = text.find(v)
        while start != -1:
            end = start + len(v)
            if not any(a < end and start < b for a, b, _ in spans):
                spans.append((start, end, names[_key(v)]))
            start = text.find(v, start + 1)
    out, pos = [], 0
    for a, b, ph in sorted(spans):
        out.append(text[pos:a])
        out.append(ph)
        pos = b
    out.append(text[pos:])
    return "".join(out), mapping


def placeholders_left(text: str) -> list[str]:
    return [m.group(0) for m in PLACEHOLDER_RE.finditer(text)]
