"""P5 format-conditioned values (2026-10-30, outside the paper; opt-in Exp3 trial stage).

Evidence (results/trial/exp3/detectability_20261030): fakes are told apart by value formats, e.g.
555/1234 stereotypes, @example domains where originals use company domains, lost EMP-/DOC- shapes.
A model value is kept when its format signature equals the original's and it is not a stereotype;
otherwise it is regenerated from the original's signature (digits redrawn, separators, prefixes,
country code and card brand kept; card numbers Luhn-valid). NAME/ADDRESS/COMPANY stay model text.
Never returns the original value; seeded per document and placeholder.
"""
from __future__ import annotations

import hashlib
import random
import re

from faker import Faker

from .entity_repair import extract_values
from .sanitize import PLACEHOLDER_RE, sanitize

STEREO = re.compile(r"555|1234|2345|0000|(\d)\1{3}|john\.?doe|jane\.?doe", re.I)


def stereotyped(value: str) -> bool:
    """Known placeholder values, plus 4+ consecutive ascending/descending digits (987-65-4321)."""
    d = re.sub(r"\D", "", value)
    run = max((len(m.group(0)) for m in re.finditer(r"(?:0(?=1)|1(?=2)|2(?=3)|3(?=4)|4(?=5)|5(?=6)|6(?=7)|7(?=8)|8(?=9))+\d", d)),
              default=0)
    down = max((len(m.group(0)) for m in re.finditer(r"(?:9(?=8)|8(?=7)|7(?=6)|6(?=5)|5(?=4)|4(?=3)|3(?=2)|2(?=1)|1(?=0))+\d", d)),
               default=0)
    return bool(STEREO.search(value)) or max(run, down) >= 4
DIGIT_KINDS = {"PHONE", "EMPLOYEE_ID", "DOC_ID", "SSN", "PROJECT"}
DOMAIN_KINDS = {"EMAIL", "URL"}


def signature(value: str) -> str:
    s = re.sub(r"\d", "9", re.sub(r"[A-Z]", "A", re.sub(r"[a-z]", "a", value)))
    return re.sub(r"(9)\1+|(A)\2+|(a)\3+", lambda m: m.group(0)[0] + "+", s)


def _domain(value: str) -> str:
    m = re.search(r"(?:@|//(?:www\.)?)([\w.-]+)", value)
    return m.group(1).lower() if m else ""


def _redraw_digits(value: str, rng: random.Random, keep_prefix: int = 0) -> str:
    out = []
    for i, c in enumerate(value):
        out.append(c if not c.isdigit() or i < keep_prefix else str(rng.randint(1 if i == 0 else 0, 9)))
    return "".join(out)


def _luhn_fix(digits: str) -> str:
    body = digits[:-1]
    total = sum((2 * int(d) - 9 if 2 * int(d) > 9 else 2 * int(d)) if i % 2 == len(body) % 2 else int(d)
                for i, d in enumerate(body))
    return body + str((10 - total % 10) % 10)


def _phone_prefix(value: str) -> int:
    m = re.match(r"(\+\d{1,3}\s?|001-|\(?\d{3}\)?[-.\s]?)", value)
    return len(m.group(1)) if m and value.startswith(("+", "001-")) else 0


def regenerate(kind: str, original: str, model: str, rng: random.Random, fake: Faker) -> str:
    if kind in DIGIT_KINDS:
        if kind == "PROJECT":  # keep the model's word, original's word-number shape
            words = re.findall(r"[A-Za-z]+", model)
            word = words[-1] if words and words[-1].lower() != "project" else fake.word().title()
            return re.sub(r"^[A-Za-z]+", word, _redraw_digits(original, rng))
        keep = _phone_prefix(original) if kind == "PHONE" else len("DOC-") if kind == "DOC_ID" else 0
        value = _redraw_digits(original, rng, keep)
        if kind == "DOC_ID":
            value = re.sub(r"^DOC-\d{4}", f"DOC-{rng.randint(2018, 2025)}", value)
        return value
    if kind in DOMAIN_KINDS:
        dom = _domain(original)
        tld = dom.rsplit(".", 1)[-1] if "." in dom else "com"
        new = dom if dom.startswith("example.") else f"{fake.last_name().lower()}.{tld}"
        if kind == "EMAIL":
            local = model.split("@")[0] if "@" in model and not stereotyped(model.split("@")[0]) else fake.user_name()
            return f"{local}@{new}"
        return re.sub(r"(//(?:www\.)?)[\w.-]+", lambda m: m.group(1) + new, original, count=1)
    if kind == "CREDIT_CARD":
        lines = original.split("\n")
        model_lines = model.split("\n")
        if len(lines) >= 2:  # cardholder name from the model only when that line really is a name
            name = model_lines[1].strip() if len(model_lines) >= 2 else ""
            ok = re.fullmatch(r"[A-Za-z][A-Za-z .'-]+", name) and not stereotyped(name)
            lines[1] = name if ok else fake.name()
        out = []
        for line in lines:
            m = re.match(r"^(\d{12,19})(.*)$", line)
            if m:
                num = _luhn_fix(m.group(1)[:2] + _redraw_digits(m.group(1)[2:], rng))
                rest = re.sub(r"\d{2}/\d{2}", f"{rng.randint(1, 12):02d}/{rng.randint(27, 33)}", m.group(2))
                line = num + rest
            elif re.match(r"^(CVC|CVV|CID)\b", line):
                line = _redraw_digits(line, rng)
            out.append(line)
        return "\n".join(out)
    return model


def needs_repair(kind: str, original: str, model: str) -> bool:
    if kind in DIGIT_KINDS or kind == "CREDIT_CARD":
        return signature(model) != signature(original) or stereotyped(model)
    if kind in DOMAIN_KINDS:
        a, b = _domain(original), _domain(model)
        return stereotyped(model.split("@")[0]) or (a.rsplit(".", 1)[-1] != b.rsplit(".", 1)[-1]) or (b.startswith("example.") != a.startswith("example."))
    return False


class FormatRepair:
    """One instance per model/run; keeps generated digit values unique within the run."""

    def __init__(self):
        self.used: set[tuple[str, str]] = set()

    def repair(self, doc: dict, output: str) -> tuple[str, dict]:
        template, mapping = sanitize(doc["text"], doc["pii"])
        values = extract_values(template, output)
        stats = {"fields": len(values), "kept_model": 0, "regenerated": 0}
        for ph in sorted(values):
            kind, original, model = mapping[ph]["type"], mapping[ph]["value"], values[ph]
            if not needs_repair(kind, original, model):
                stats["kept_model"] += 1
                continue
            seed = int(hashlib.sha256(f"{doc['doc_id']}\0{ph}".encode()).hexdigest()[:16], 16)
            rng, fake = random.Random(seed), Faker("en_US")
            fake.seed_instance(seed)
            for attempt in range(200):  # uniqueness is dropped after 20 tries; the original never returns
                new = regenerate(kind, original, model, rng, fake)
                key = (kind, re.sub(r"\D", "", new) or new.lower())
                unique = kind == "PROJECT" or attempt >= 20 or key not in self.used
                if new != original and unique and not stereotyped(new):
                    break
            else:
                raise ValueError(f"no safe value for {kind} in {doc['doc_id']}")
            self.used.add(key)
            values[ph] = new
            stats["regenerated"] += 1
        text = PLACEHOLDER_RE.sub(lambda m: values[m.group(0)], template)
        return text, stats
