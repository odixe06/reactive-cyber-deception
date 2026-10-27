"""Opt-in Exp3 trials; the faithful prompt and cleaner remain unchanged."""
from __future__ import annotations

import json
import re

from .prompts import SYSTEM, TYPE_HELP, clean_output
from .providers import FakerBaseline, GenParams, Result
from .sanitize import PLACEHOLDER_RE


def clean_wrappers(raw: str) -> str:
    """Remove nested model wrappers until stable; never replace document body."""
    text = raw
    while True:
        cleaned = clean_output(text)
        if cleaned == text:
            return cleaned
        text = cleaned


def faker_values(doc: dict, mapping: dict) -> dict[str, str]:
    if not mapping:
        return {}
    keys = list(mapping)
    fake = FakerBaseline().generate_doc(doc, "\x1f".join(keys), mapping, GenParams()).text
    return dict(zip(keys, fake.split("\x1f"), strict=True))


def fill_residue(text: str, doc: dict, mapping: dict) -> str:
    """Fill only remaining known placeholders with deterministic, typed Faker values.

    Does not recover a value already invented for another occurrence of that placeholder.
    This limitation must be reported when interpreting consistency improvements.
    """
    present = {m.group(0) for m in PLACEHOLDER_RE.finditer(text)}
    # Invented placeholders have no reference field: preserve them and report residue.
    present &= mapping.keys()
    if not present:
        return text
    values = faker_values(doc, mapping)
    return PLACEHOLDER_RE.sub(lambda m: values.get(m.group(0), m.group(0)), text)


def field_messages(template: str, mapping: dict) -> tuple[str, str]:
    fields = {ph: {"type": info["type"], "meaning": TYPE_HELP.get(info["type"], info["type"]),
                   "characters_approx": len(info["value"]), "lines": len(info["value"].splitlines())}
              for ph, info in mapping.items() if ph in template}
    user = ("Invent fictitious replacement values for every placeholder in this sanitized document. "
            "Return only one JSON object whose keys exactly match the listed placeholders and whose "
            "values are nonempty strings. Keep business relationships plausible; different placeholders "
            "need different values. Match approximate character lengths and line counts. "
            "Do not output or rewrite the document; software will substitute values into its exact template.\n\n"
            f"Fields:\n{json.dumps(fields)}\n\n<document>\n{template}\n</document>")
    return SYSTEM, user


def generate_fields(provider, doc: dict, template: str, mapping: dict, params: GenParams) -> Result:
    system, user = field_messages(template, mapping)
    raw, usage, finish = provider.complete(system, user, params)
    return Result(text=render_fields(raw, template, mapping), raw=raw, usage=usage, finish=finish)


def render_fields(raw: str, template: str, mapping: dict) -> str:
    text = re.sub(r"^```(?:json)?\s*\n(.*?)\n```$", r"\1", raw.strip(), flags=re.S)
    values = json.loads(text)
    expected = {m.group(0) for m in PLACEHOLDER_RE.finditer(template)}
    if not isinstance(values, dict) or set(values) != expected:
        raise ValueError("field JSON keys must match template placeholders exactly")
    if any(not isinstance(v, str) or not v.strip() or PLACEHOLDER_RE.search(v) for v in values.values()):
        raise ValueError("field JSON values must be nonempty strings without placeholders")
    if len(set(values.values())) != len(values):
        raise ValueError("different placeholders require distinct values")
    rendered = PLACEHOLDER_RE.sub(lambda m: values[m.group(0)], template)
    if any(info["value"] in rendered for info in mapping.values()):
        raise ValueError("rendered document contains an original sensitive value")
    return rendered


def repair_fields(raw: str, doc: dict, template: str, mapping: dict, sentence_style: bool = False) -> tuple[str, dict]:
    """Trial hybrid: extract JSON, canonicalize keys, fill invalid fields with typed Faker.

    Predetermined validation rules, independent of FC/CC/SS. Every fallback is counted.
    """
    obj = {}
    found = False
    for match in re.finditer(r"\{", raw):
        try:
            candidate, _ = json.JSONDecoder().raw_decode(raw[match.start():])
        except json.JSONDecodeError:
            continue
        if isinstance(candidate, dict):
            obj, found = candidate, True
            break
    obj = {(k if k.startswith("[[") else f"[[{k}]]"): v for k, v in obj.items()}
    expected = {m.group(0) for m in PLACEHOLDER_RE.finditer(template)}
    fallback = faker_values(doc, mapping)
    values, n_fallback, n_punctuation = {}, 0, 0
    for ph in sorted(expected):
        value = obj.get(ph)
        removed = 0
        n_lines = len(mapping[ph]["value"].splitlines())
        if isinstance(value, str) and n_lines > 1:
            value = value.replace("\\n", "\n")
        no_breaks = not re.search(r"[.!?](?:\s|$)", mapping[ph]["value"])
        if sentence_style and no_breaks and isinstance(value, str):
            value, removed = re.subn(r"[.!?](?=\s|$)", "", value)
        valid = (isinstance(value, str) and bool(value.strip()) and not PLACEHOLDER_RE.search(value)
                 and len(value.splitlines()) == n_lines and value not in values.values()
                 and not any(info["value"] in value for info in mapping.values()))
        if not valid:
            value = fallback[ph]
            removed = 0
            if sentence_style and no_breaks:
                value, removed = re.subn(r"[.!?](?=\s|$)", "", value)
            n_fallback += 1
        n_punctuation += removed
        values[ph] = value
    rendered = render_fields(json.dumps(values), template, mapping)
    return rendered, {"json_found": found, "total_fields": len(expected), "fallback_fields": n_fallback,
                      "model_fields": len(expected) - n_fallback, "extra_keys_ignored": len(set(obj) - expected),
                      "boundary_punctuation_removed": n_punctuation, "sentence_style": sentence_style}
