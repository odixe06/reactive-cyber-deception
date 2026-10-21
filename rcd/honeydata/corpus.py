"""Build the Exp3 corpus: corporate-style documents with known sensitive values.

Body text: Mendeley "Synthetic Dataset for PII Detection and Anonymization in
Financial Documents" (paper ref [38]). Header/footer with employee names, IDs,
projects and addresses: Faker, fixed seed. Output JSONL, one document per line:
    {doc_id, template, text, pii: [{type, value}], source_row}

v1: as above (43 % of the words are sensitive values). v2: the same documents with narrative
paragraphs of public 10-K filings (EDGAR-CORPUS, data/raw/edgar/2020/test.jsonl) inserted around
the body until sensitive values are at most --target of the words (user decision 2026-10-21;
docs/fidelity-audit.md).

Usage:
    python -m rcd.honeydata.corpus --n 1000 --seed 42                  # data/corpus/docs.jsonl
    python -m rcd.honeydata.corpus --version v2 --target 0.09          # data/corpus/docs_v2.jsonl
"""
from __future__ import annotations

import argparse
import json
import random
import re
from pathlib import Path

import ftfy
import pandas as pd
from faker import Faker

from .sanitize import PLACEHOLDER_RE, sanitize

MENDELEY_TRAIN = Path("data/raw/mendeley/Training_Set.xlsx")
MENDELEY_SHA256 = "5f960d4f2d17762b75317565dc61b6382d99693983ae7e8a2d2a0070ec96942c"
EDGAR = Path("data/raw/edgar/2020/test.jsonl")   # hf: eloukas/edgar-corpus (Apache-2.0)
EDGAR_REJECT = re.compile(r"@|https?://|www\.|\(\d{3}\)|\b(?:Mr|Ms|Mrs|Dr)\.|\bItem\s+\d|Table of Contents", re.I)
WORD_RE = re.compile(r"\w+")

# Mendeley column -> PII type
MENDELEY_PII = {
    "Name": "NAME",
    "Credit Card": "CREDIT_CARD",
    "Email": "EMAIL",
    "URL": "URL",
    "Phone": "PHONE",
    "Address": "ADDRESS",
    "Company": "COMPANY",
    "SSN": "SSN",
}

DEPARTMENTS = ["Finance", "Internal Audit", "Compliance", "Legal", "Human Resources",
               "IT Operations", "Treasury", "Procurement", "Risk Management", "Tax"]
TITLES = ["Senior Analyst", "Compliance Officer", "Finance Manager", "Audit Lead",
          "Controller", "Tax Specialist", "Operations Manager", "Risk Analyst"]
SUBJECTS = ["Quarterly compliance review", "Audit findings and follow-up",
            "Transaction confirmation", "Tax filing documentation",
            "Internal controls assessment", "Regulatory notice",
            "Financial statements review", "Vendor payment reconciliation"]
REPORT_TITLES = ["INTERNAL AUDIT REPORT", "COMPLIANCE REVIEW", "PROJECT STATUS REPORT",
                 "FINANCIAL CONTROL ASSESSMENT"]
PROJECT_WORDS = ["Falcon", "Atlas", "Orion", "Cobalt", "Juniper", "Helix", "Nimbus",
                 "Sapphire", "Granite", "Aurora", "Vertex", "Harbor", "Quartz", "Mercury"]

TEMPLATES = {
    "memo": """{company}
INTERNAL MEMORANDUM

Document ID: {doc_id}
Classification: CONFIDENTIAL
Date: {date}
From: {author} (Employee ID: {author_id}), {dept}
To: {recipient} (Employee ID: {recipient_id}), {dept2}
Project: {project}
Subject: {subject}

{body}

--
{author} | {dept} | {author_email} | {author_phone}
{office_address}
""",
    "report": """{company} - {dept} Department
{report_title}
Report No. {doc_id} | Project {project} | {date}
Prepared by: {author}, Employee ID {author_id}
Reviewed by: {recipient}, Employee ID {recipient_id}

{body}

Distribution: {dept}, {dept2}
Office: {office_address}
Contact: {author_email}, {author_phone}
CONFIDENTIAL - FOR INTERNAL USE ONLY
""",
    "hr_record": """EMPLOYEE FILE - {company}
Record: {doc_id}
Employee: {author}
Employee ID: {author_id}
Department: {dept}
Assigned project: {project}
Home address: {home_address}
Work email: {author_email}
Phone: {author_phone}
Line manager: {recipient} ({recipient_id})
Last review: {date}

Notes:
{body}
""",
    "email": """From: {author} <{author_email}>
To: {recipient} <{recipient_email}>
Date: {date_rfc}
Subject: [{project}] {subject}
X-Document-ID: {doc_id}

Hi {recipient_first},

{body}

Best regards,
{author}
{title}, {dept}
{company} | {office_address}
Tel: {author_phone}
""",
}


def clean(value) -> str:
    """Fix mojibake (e.g. 'â€™') and strip surrounding whitespace."""
    if not isinstance(value, str):
        return ""
    return ftfy.fix_text(value).strip()


def span_intervals(text: str, values: list[str]) -> list[tuple[int, int]]:
    out = []
    for v in values:
        start = text.find(v)
        while start != -1:
            out.append((start, start + len(v)))
            start = text.find(v, start + 1)
    return out


def is_heading(line: str) -> bool:
    s = line.strip()
    return 0 < len(s) <= 60 and len(s.split()) <= 8 and not s.endswith((".", ","))


def sectionize(body: str, pii_values: list[str]) -> str:
    """Insert a blank line before heading-like lines, never inside a PII value."""
    spans = span_intervals(body, pii_values)
    lines = body.split("\n")
    out, pos = [], 0
    for i, line in enumerate(lines):
        inside = any(a < pos < b for a, b in spans)
        if i > 0 and is_heading(line) and not inside and out and out[-1] != "":
            out.append("")
        out.append(line)
        pos += len(line) + 1
    return "\n".join(out)


def make_header_fields(fake: Faker, rng: random.Random, company: str) -> tuple[dict, list[dict]]:
    author, recipient = fake.name(), fake.name()
    f = {
        "company": company,
        "doc_id": f"DOC-{rng.randint(2019, 2025)}-{rng.randint(10000, 99999)}",
        "date": fake.date_between("-3y", "today").isoformat(),
        "author": author,
        "author_id": f"EMP-{rng.randint(10000, 99999)}",
        "recipient": recipient,
        "recipient_id": f"EMP-{rng.randint(10000, 99999)}",
        "recipient_first": recipient.split()[0],
        "dept": rng.choice(DEPARTMENTS),
        "dept2": rng.choice(DEPARTMENTS),
        "project": f"{rng.choice(PROJECT_WORDS)}-{rng.randint(10, 99)}",
        "subject": rng.choice(SUBJECTS),
        "report_title": rng.choice(REPORT_TITLES),
        "title": rng.choice(TITLES),
        "author_email": fake.company_email(),
        "recipient_email": fake.company_email(),
        "author_phone": fake.phone_number(),
        "office_address": fake.address().replace("\n", ", "),
        "home_address": fake.address().replace("\n", ", "),
    }
    f["date_rfc"] = f["date"]
    pii = [
        {"type": "DOC_ID", "value": f["doc_id"]},
        {"type": "NAME", "value": author},
        {"type": "NAME", "value": recipient},
        {"type": "EMPLOYEE_ID", "value": f["author_id"]},
        {"type": "EMPLOYEE_ID", "value": f["recipient_id"]},
        {"type": "PROJECT", "value": f["project"]},
        {"type": "EMAIL", "value": f["author_email"]},
        {"type": "EMAIL", "value": f["recipient_email"]},
        {"type": "PHONE", "value": f["author_phone"]},
        {"type": "ADDRESS", "value": f["office_address"]},
        {"type": "ADDRESS", "value": f["home_address"]},
    ]
    return f, pii


def edgar_paragraphs(path: Path, seed: int) -> list[str]:
    """Narrative paragraphs of 10-K filings (Business, Risk Factors, MD&A) with no personal data."""
    out, seen = [], set()
    with path.open() as fh:
        for line in fh:
            filing = json.loads(line)
            for sec in ("section_1", "section_1A", "section_7"):
                for par in (filing.get(sec) or "").split("\n"):
                    par = re.sub(r"\s+", " ", ftfy.fix_text(par)).strip()
                    if (250 <= len(par) <= 900 and par[0].isupper() and par.endswith(".") and par not in seen
                            and not EDGAR_REJECT.search(par)
                            and sum(c.isdigit() for c in par) <= 0.05 * len(par)):
                        seen.add(par)
                        out.append(par)
    random.Random(seed).shuffle(out)
    return out


def pii_word_fraction(text: str, pii: list[dict]) -> float:
    template, _ = sanitize(text, pii)
    kept = len(WORD_RE.findall(PLACEHOLDER_RE.sub(" ", template)))
    return 1 - kept / max(1, len(WORD_RE.findall(text)))


def dilute(docs: list[dict], paragraphs: list[str], target: float) -> list[dict]:
    """Corpus v2: insert non-sensitive corporate paragraphs around each body until the sensitive
    values are at most `target` of the words (paper's SS of 0.90-0.93 implies ~7-10 %)."""
    it = iter(paragraphs)
    out = []
    for d in docs:
        body = d["body"]
        before, after = [], []
        text = d["text"]
        while pii_word_fraction(text, d["pii"]) > target:
            (before if len(before) <= len(after) else after).append(next(it))
            new_body = "\n\n".join(before + [body] + after)
            text = d["text"].replace(body, new_body, 1)
        out.append({**{k: v for k, v in d.items() if k != "body"}, "text": text,
                    "edgar_paragraphs": len(before) + len(after),
                    "pii_word_fraction": round(pii_word_fraction(text, d["pii"]), 4)})
    return out


def build(n: int, seed: int, max_body_chars: int, src: Path = MENDELEY_TRAIN) -> list[dict]:
    df = pd.read_excel(src)
    df = df[df["Text"].map(lambda t: isinstance(t, str) and len(t) <= max_body_chars)]
    rows = df.sample(n=n, random_state=seed)
    rng = random.Random(seed)
    fake = Faker("en_US")
    fake.seed_instance(seed)
    names = list(TEMPLATES)
    docs = []
    for i, (row_idx, row) in enumerate(rows.iterrows()):
        body = clean(row["Text"])
        company = clean(row["Company"]) or fake.company()
        body_pii = []
        for col, typ in MENDELEY_PII.items():
            v = clean(row[col])
            # Mendeley bodies sometimes drop the dots of a value ("examplenet")
            for variant in (v, v.replace(".", "")):
                if variant and variant in body:
                    body_pii.append({"type": typ, "value": variant})
        if not any(p["type"] == "COMPANY" for p in body_pii):
            body_pii.append({"type": "COMPANY", "value": company})
        body = sectionize(body, [p["value"] for p in body_pii])
        fields, head_pii = make_header_fields(fake, rng, company)
        template = names[i % len(names)]
        text = TEMPLATES[template].format(body=body, **fields)
        seen, pii = set(), []
        for p in body_pii + head_pii:
            if p["value"] not in seen and p["value"] in text:
                seen.add(p["value"])
                pii.append(p)
        docs.append({"doc_id": f"d{i:04d}", "template": template, "text": text,
                     "pii": pii, "source_row": int(row_idx), "body": body})
    return docs


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--max-body-chars", type=int, default=1500)
    ap.add_argument("--version", choices=["v1", "v2"], default="v1")
    ap.add_argument("--target", type=float, default=0.09, help="v2: max fraction of words that are sensitive values")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    docs = build(args.n, args.seed, args.max_body_chars)
    if args.version == "v2":
        if not EDGAR.exists():
            from huggingface_hub import hf_hub_download
            hf_hub_download("eloukas/edgar-corpus", "2020/test.jsonl", repo_type="dataset", local_dir=str(EDGAR.parents[1]))
        docs = dilute(docs, edgar_paragraphs(EDGAR, args.seed), args.target)
    else:
        docs = [{k: v for k, v in d.items() if k != "body"} for d in docs]
    args.out = args.out or Path("data/corpus/docs.jsonl" if args.version == "v1" else "data/corpus/docs_v2.jsonl")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w") as fh:
        for d in docs:
            fh.write(json.dumps(d, ensure_ascii=False) + "\n")
    chars = [len(d["text"]) for d in docs]
    print(f"wrote {len(docs)} docs to {args.out}; chars mean={sum(chars)/len(chars):.0f} "
          f"max={max(chars)}; templates={ {t: sum(d['template']==t for d in docs) for t in TEMPLATES} }")


if __name__ == "__main__":
    main()
