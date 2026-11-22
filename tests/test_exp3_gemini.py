import json
from types import SimpleNamespace

from experiments.exp3.gemini_generate import completed, next_reset, quota_details, record_response


def test_schema_failure_is_preserved_and_not_inferred_again(tmp_path):
    doc = {"doc_id": "d0000", "text": "From: Jane Roe", "pii": [{"type": "NAME", "value": "Jane Roe"}]}
    row = record_response(doc, 1, "not valid JSON", {}, "STOP", "version", "key1", "prompt")
    assert row["raw"] == "not valid JSON" and row["error"] and row["api_error"] is None
    path = tmp_path / "raw.jsonl"
    path.write_text(json.dumps(row) + "\n" + json.dumps({"doc_id": "d0000", "raw": None, "api_error": "network"}) + "\n")
    assert completed(path)["d0000"]["raw"] == "not valid JSON"


def test_only_quota_fields_are_retained_from_sdk_errors():
    error = SimpleNamespace(code=429, details={"error": {"message": "SECRET", "details": [
        {"violations": [{"quotaId": "GenerateRequestsPerDay", "quotaValue": "500", "private": "SECRET"}]},
        {"retryDelay": "11s"}]}})
    result = quota_details(error)
    assert result["daily"] and result["retry_s"] == 12 and "SECRET" not in json.dumps(result)
    assert result["violations"][0]["quotaValue"] == "500"


def test_daily_reset_uses_pacific_midnight():
    from datetime import datetime
    from zoneinfo import ZoneInfo
    now = datetime(2026, 11, 17, 10, 0, tzinfo=ZoneInfo("America/Los_Angeles")).timestamp()
    reset = datetime.fromtimestamp(next_reset(now), ZoneInfo("America/Los_Angeles"))
    assert (reset.day, reset.hour, reset.minute) == (18, 0, 1)
