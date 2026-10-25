import json

import pytest

from rcd.honeydata.processing import clean_wrappers, field_messages, fill_residue, generate_fields, repair_fields
from rcd.honeydata.providers import GenParams
from rcd.honeydata.sanitize import sanitize


DOC = {"doc_id": "test", "text": "From: Jane Roe\nTo: John Doe\nJane Roe.\n",
       "pii": [{"type": "NAME", "value": "Jane Roe"}, {"type": "NAME", "value": "John Doe"}]}


def test_nested_wrappers_and_residue_are_repaired_consistently():
    template, mapping = sanitize(DOC["text"], DOC["pii"])
    wrapped = f"Here is the document:\n\n<document>\n{template}</document>"
    cleaned = clean_wrappers(wrapped)
    assert cleaned == template
    result = fill_residue(cleaned, DOC, mapping)
    lines = result.splitlines()
    assert lines[0].removeprefix("From: ") == lines[2].removesuffix(".")
    assert lines[0].removeprefix("From: ") != lines[1].removeprefix("To: ")
    assert "[[" not in result
    assert all(p["value"] not in result for p in DOC["pii"])


def test_field_prompt_hides_pii_and_render_preserves_template():
    template, mapping = sanitize(DOC["text"], DOC["pii"])
    system, user = field_messages(template, mapping)
    assert all(p["value"] not in system + user for p in DOC["pii"])

    class Provider:
        def complete(self, system, user, params):
            return json.dumps({"[[NAME_1]]": "Alice Smith", "[[NAME_2]]": "Bob Jones"}), {}, "stop"

    result = generate_fields(Provider(), DOC, template, mapping, GenParams())
    assert result.text == "From: Alice Smith\nTo: Bob Jones\nAlice Smith.\n"


def test_residue_repair_preserves_invented_placeholders():
    template, mapping = sanitize(DOC["text"], DOC["pii"])
    result = fill_residue(template + "[[NAME_99]]", DOC, mapping)
    assert "[[NAME_99]]" in result and "[[NAME_1]]" not in result


def test_field_repair_extracts_json_and_accounts_for_missing_values():
    template, mapping = sanitize(DOC["text"], DOC["pii"])
    text, stats = repair_fields('Here is JSON:\n```json\n{"NAME_1":"Alice Smith"}\n```\nDone.',
                                DOC, template, mapping)
    assert text.startswith("From: Alice Smith\n") and text.endswith("Alice Smith.\n")
    assert "[[" not in text and "John Doe" not in text
    assert stats["model_fields"] == 1 and stats["fallback_fields"] == 1


def test_field_repair_rejects_original_pii_even_inside_model_json():
    template, mapping = sanitize(DOC["text"], DOC["pii"])
    text, stats = repair_fields('{"NAME_1":"Jane Roe", "NAME_2":"John Doe"}', DOC, template, mapping)
    assert all(p["value"] not in text for p in DOC["pii"])
    assert stats["fallback_fields"] == 2


def test_sentence_style_removes_added_boundaries_without_replacing_model_names():
    template, mapping = sanitize(DOC["text"], DOC["pii"])
    raw = '{"NAME_1":"Evelyn R. Warner", "NAME_2":"Dr. Alice Smith"}'
    text, stats = repair_fields(raw, DOC, template, mapping, sentence_style=True)
    assert text == "From: Evelyn R Warner\nTo: Dr Alice Smith\nEvelyn R Warner.\n"
    assert stats["model_fields"] == 2 and stats["fallback_fields"] == 0
    assert stats["boundary_punctuation_removed"] == 2


@pytest.mark.parametrize("values", [{"[[NAME_1]]": "Alice Smith"},
                                  {"[[NAME_1]]": "Jane Roe", "[[NAME_2]]": "Bob Jones"},
                                  {"[[NAME_1]]": "Alice Smith", "[[NAME_2]]": "[[NAME_2]]"},
                                  {"[[NAME_1]]": "Alice Smith", "[[NAME_2]]": "Alice Smith"}])
def test_field_generation_rejects_incomplete_leaking_or_invalid_values(values):
    template, mapping = sanitize(DOC["text"], DOC["pii"])

    class Provider:
        def complete(self, *args):
            return json.dumps(values), {}, "stop"

    with pytest.raises(ValueError):
        generate_fields(Provider(), DOC, template, mapping, GenParams())
