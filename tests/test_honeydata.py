import json
from collections import Counter
from pathlib import Path

import pytest

from rcd.honeydata import metrics as M
from rcd.honeydata.prompts import build_messages, clean_output
from rcd.honeydata.providers import FakerBaseline, GenParams
from rcd.honeydata.sanitize import PLACEHOLDER_RE, sanitize

CORPUS = Path("data/corpus/docs.jsonl")

DOC = {
    "doc_id": "t1",
    "text": "ACME Corp\nMEMO\n\nFrom: Jane Roe (EMP-12345)\nMail jane@acme.com or jane@acmecom.\n\nSigned, Jane Roe.\n",
    "pii": [{"type": "COMPANY", "value": "ACME Corp"}, {"type": "NAME", "value": "Jane Roe"},
            {"type": "EMPLOYEE_ID", "value": "EMP-12345"}, {"type": "EMAIL", "value": "jane@acme.com"},
            {"type": "EMAIL", "value": "jane@acmecom"}],
}


def fill(template, mapping):
    return PLACEHOLDER_RE.sub(lambda m: mapping[m.group(0)]["value"], template)


def test_sanitize_removes_every_value_and_reuses_placeholders():
    t, mapping = sanitize(DOC["text"], DOC["pii"])
    for p in DOC["pii"]:
        assert p["value"] not in t
    assert t.count("[[NAME_1]]") == 2
    # the dot-stripped variant is the same entity, hence the same placeholder
    assert t.count("[[EMAIL_1]]") == 2 and "[[EMAIL_2]]" not in t


def test_sanitize_roundtrip_without_variants():
    pii = [p for p in DOC["pii"] if p["value"] != "jane@acmecom"]
    text = DOC["text"].replace("jane@acmecom", "x")
    t, mapping = sanitize(text, pii)
    assert fill(t, mapping) == text


def test_metrics_identity_and_bounds():
    o = DOC["text"]
    assert M.fc(o, o) == pytest.approx(1.0)
    assert M.ss(o, o) == pytest.approx(1.0)
    assert M.jsd(Counter("ab"), Counter("cd")) == pytest.approx(1.0)
    assert 0.0 <= M.fc(o, "x") <= 1.0
    p, q = Counter("aab"), Counter("abb")
    assert M.jsd(p, q) == pytest.approx(M.jsd(q, p))


def test_fc_matches_equation_1():
    o = "a, b.\n\nc\n"            # S=2, P=2, L=(5+1)/2=3
    f = "a b\n"                   # S=1, P=0, L=3
    assert M.fc(o, f) == pytest.approx(1 - (1 + 2 + 0) / (2 + 2 + 3))


def test_leakage_and_residue():
    _, mapping = sanitize(DOC["text"], DOC["pii"])
    assert M.leakage(DOC["text"], mapping) == 1.0
    assert M.residue("x [[NAME_1]] y [[SSN_2]]") == 2


def test_faker_baseline_replaces_all_values():
    t, mapping = sanitize(DOC["text"], DOC["pii"])
    r = FakerBaseline().generate_doc(DOC, t, mapping, GenParams())
    assert M.residue(r.text) == 0
    assert M.leakage(r.text, mapping) == 0.0


def test_prompt_lists_only_present_types():
    t, _ = sanitize(DOC["text"], DOC["pii"])
    _, user = build_messages(t)
    assert "- NAME:" in user and "- SSN:" not in user and t in user


@pytest.mark.parametrize("raw", ["```text\nHello\nWorld\n```", "Here is the document:\n\nHello\nWorld",
                                 "<think>plan</think>\nHello\nWorld", "<document>\nHello\nWorld\n</document>"])
def test_clean_output_strips_wrappers(raw):
    assert clean_output(raw) == "Hello\nWorld\n"


@pytest.mark.skipif(not CORPUS.exists(), reason="corpus not built")
def test_corpus_sanitization_leaves_no_value():
    docs = [json.loads(line) for line in CORPUS.open()]
    assert len(docs) == 1000
    for d in docs[:200]:
        t, _ = sanitize(d["text"], d["pii"])
        assert not any(p["value"] in t for p in d["pii"]), d["doc_id"]
