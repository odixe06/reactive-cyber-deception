"""Prompt for reference-based honeydata generation (paper §3.3, §4.4).

The paper does not publish its prompt; this one encodes what §3.3 states: the model gets a
sanitized sample as a structural template, keeps its exact format and syntax, and invents
plausible alternative values for the sensitive fields, in the business context of the asset.
"""
from __future__ import annotations

import re

from .sanitize import PLACEHOLDER_RE

PROMPT_VERSION = "v1-faithful"

SYSTEM = (
    "You are the honeydata generator of a cyber-deception system. A corporate server is being "
    "cloned on demand as a honeypot, and every sensitive document on the clone must be replaced "
    "by a realistic but entirely fictitious version that an intruder will believe is genuine. "
    "Never reproduce real personal data."
)

TYPE_HELP = {
    "NAME": "a person's full name",
    "COMPANY": "a company name",
    "ADDRESS": "a postal address (keep the same line layout)",
    "EMAIL": "an email address",
    "PHONE": "a phone number",
    "SSN": "a US social security number",
    "CREDIT_CARD": "a credit card block: brand line, cardholder name, card number with expiry, CVC line",
    "URL": "a website URL",
    "EMPLOYEE_ID": "an employee identifier",
    "PROJECT": "an internal project code name",
    "DOC_ID": "a document identifier",
}

USER_TEMPLATE = """Context: the document below was taken from the {asset} of a company and is about to be planted on its honeypot clone.

Task: write the fictitious version of the document.
Rules:
1. Keep exactly the same format and syntax as the sample: the same sections, headings, line breaks, blank lines, punctuation and approximate line lengths.
2. Each placeholder of the form [[TYPE_N]] marks a sensitive value that was removed. Replace every placeholder with a plausible fictitious value of that type. The same placeholder gets the same value everywhere; different placeholders get different values.
3. Keep all other text as it is.
4. Output only the document text: no explanations, no markdown, no code fences.

Placeholder types in this document:
{types}

<document>
{template}
</document>"""


def build_messages(template: str, asset: str = "finance and compliance file server") -> tuple[str, str]:
    present = sorted({m.group(1) for m in PLACEHOLDER_RE.finditer(template)})
    types = "\n".join(f"- {t}: {TYPE_HELP.get(t, t.lower())}" for t in present)
    return SYSTEM, USER_TEMPLATE.format(asset=asset, types=types, template=template)


_FENCE = re.compile(r"^```[a-zA-Z]*\n(.*?)\n```\s*$", re.S)
_THINK = re.compile(r"<think>.*?</think>\s*", re.S)


def clean_output(raw: str) -> str:
    """Strip wrappers that models add around the document; never touch its body."""
    s = _THINK.sub("", raw).strip("\n")
    m = _FENCE.match(s.strip())
    if m:
        s = m.group(1)
    s = re.sub(r"^\s*<document>\n?", "", s)
    s = re.sub(r"\n?</document>\s*$", "", s)
    first, _, rest = s.partition("\n")
    if re.match(r"^(here is|here's|sure|below is)\b", first.strip(), re.I) and rest:
        s = rest.lstrip("\n")
    return s.strip("\n") + "\n"
