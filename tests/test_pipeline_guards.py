"""P1/P2/P3 guards (2026-10-30): artifact gate decisions and mgmt policy commands stay as evaluated."""
import sys
from pathlib import Path

from rcd.honeydata.gate import approve, known_value_hits, verify

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lab"))
import clone_manager as cm  # noqa: E402

DOC = {"name": "memo.txt", "text": "From: Jane Roe, card 4111 1111 1111 1111", "pii": [
    {"type": "NAME", "value": "Jane Roe"}, {"type": "CREDIT_CARD", "value": "4111 1111 1111 1111"}]}


def test_gate_accepts_clean_and_pins_hash():
    d = approve("a", {"memo.txt": "From: John Poe, card 5500 0000 0000 0004"}, [DOC])
    assert d["approved"] and not verify({"memo.txt": "From: John Poe, card 5500 0000 0000 0004"}, d)
    assert verify({"memo.txt": "changed"}, d) == ["memo.txt"]


def test_gate_rejects_each_policy_violation():
    cases = {"../memo.txt": "x", "memo.txt": "[[NAME_1]] and Here"}
    assert set(approve("a", cases, [DOC])["rejected"]) == {"../memo.txt", "memo.txt"}
    for text, reason in [("", "empty"), ("Here is the memo", "llm_preamble"),
                         ("jane ROE", "known_sensitive_value"), ("4111-1111.1111 1111", "known_sensitive_value")]:
        assert reason in approve("a", {"memo.txt": text}, [DOC])["rejected"]["memo.txt"]
    assert approve("a", {}, [DOC])["rejected"] == {"memo.txt": ["missing"]}


def test_digit_rule_needs_whole_run():
    assert not known_value_hits("order 941111111111111112", ["4111 1111 1111 1111"])


def test_mgmt_policy_only_when_enabled():
    cm.MGMT_POLICY = False
    assert "isolated" not in cm.mgmt_port_cmd("vm20m")
    cm.MGMT_POLICY = True
    assert cm.mgmt_port_cmd("vm20m").endswith("bridge link set dev vm20m isolated on")
    cm.MGMT_POLICY = False


def test_format_repair_never_returns_original_and_keeps_shape():
    from rcd.honeydata.format_repair import FormatRepair, signature, stereotyped
    doc = {"doc_id": "t1", "text": "Project: Aurora-84. Call 001-626-254-2351x16155. SSN 605-90-3781.",
           "pii": [{"type": "PROJECT", "value": "Aurora-84"}, {"type": "PHONE", "value": "001-626-254-2351x16155"},
                   {"type": "SSN", "value": "605-90-3781"}]}
    fr = FormatRepair()
    fr.used = {("PROJECT", str(n)) for n in range(10, 100)}  # saturated pool must not force the original
    out, stats = fr.repair(doc, "Project: Project Nova. Call (555) 901-2345. SSN 987-65-4321.")
    assert "Aurora-84" not in out and "605-90-3781" not in out and "2351x16155" not in out
    assert stats["regenerated"] == 3
    phone = out.split("Call ")[1].split(". SSN")[0]
    assert signature(phone) == signature("001-626-254-2351x16155") and not stereotyped(phone)


def test_format_repair_redraws_card_security_code():
    import random
    from faker import Faker
    from rcd.honeydata.format_repair import regenerate
    original = "American Express\nHerbert Brown\n343510429054475 09/33\nCID: 5553"
    new = regenerate("CREDIT_CARD", original, "AMEX\nAnn Lee\n1\nCID: 1", random.Random(1), Faker())
    assert new.split("\n")[3] != "CID: 5553" and new.split("\n")[1] == "Ann Lee"
    odd = regenerate("CREDIT_CARD", original, "VISA: John Doe\n4111 1111 1111 1111", random.Random(1), Faker())
    assert "4111" not in odd and "John Doe" not in odd


def test_ci_clone_without_honeydata_is_wiped_and_attested(tmp_path, monkeypatch):
    import hashlib
    import subprocess
    import types
    import pytest
    from fastapi import HTTPException
    monkeypatch.setattr(cm, "ARTIFACT_GATE", True)
    monkeypatch.setattr(cm, "RUNTIME", tmp_path)
    monkeypatch.setattr(cm, "sh", lambda cmd: "")
    req = cm.CloneReq(pillar="C")
    assert cm.sink_files(req, None) == {} and cm.sink_files(cm.CloneReq(pillar="A"), None) is None
    cm.honeydata_iso("clone20", {}, "victim1")  # wipe ISO: manifest only, nothing to approve
    assert (tmp_path / "clone20-hd/MANIFEST").exists() and not list((tmp_path / "clone20-hd/files").iterdir())
    listing = {"stdout": ""}
    monkeypatch.setattr(cm.subprocess, "run", lambda *a, **k: types.SimpleNamespace(returncode=0, stdout=listing["stdout"]))
    cm.attest(req, {"mgmt_ip": "10.99.0.20"}, {})  # empty /srv/corp passes
    listing["stdout"] = "abc  ./memo_d0000.txt\n"  # the image kept a real file
    with pytest.raises(HTTPException) as e:
        cm.attest(req, {"mgmt_ip": "10.99.0.20"}, {})
    assert e.value.status_code == 422 and e.value.detail["unexpected"] == ["memo_d0000.txt"]
    good = {"a.txt": "fake"}
    listing["stdout"] = f"{hashlib.sha256(b'fake').hexdigest()}  ./a.txt\n"
    cm.attest(req, {"mgmt_ip": "10.99.0.20"}, good)
    cm.attest(cm.CloneReq(pillar="A"), {"mgmt_ip": "x"}, None)  # availability clones are not attested


def test_qemu_alive_detects_exit():
    import subprocess
    import psutil
    p = subprocess.Popen(["sleep", "0.01"])
    proc = psutil.Process(p.pid)
    p.wait()
    assert not cm.qemu_alive(proc)


def test_service_combo_method_repairs_fields_and_passes_gate(monkeypatch):
    import json as js
    import re
    from fastapi.testclient import TestClient
    from rcd.honeydata import service
    from rcd.honeydata.sanitize import PLACEHOLDER_RE

    class Stub:  # returns the field JSON a model would, with a stereotyped phone the repair must replace
        def complete(self, system, user, params):
            keys = sorted({m.group(0) for m in PLACEHOLDER_RE.finditer(user)})
            return js.dumps({k: ("(555) 123-4567" if "PHONE" in k else f"Value {i} Smith") for i, k in enumerate(keys)}), {}, "stop"
    monkeypatch.setattr(service, "provider", lambda spec: Stub())
    monkeypatch.setenv("HONEYDATA_METHOD", "combo")
    doc = {"name": "memo.txt", "doc_id": "d1", "text": "From: Jane Roe. Call +1-202-555-0143 today.",
           "pii": [{"type": "NAME", "value": "Jane Roe"}, {"type": "PHONE", "value": "+1-202-555-0143"}]}
    out = TestClient(service.app).post("/generate", json={"docs": [doc]}).json()
    assert not out["errors"], out["errors"]
    text = out["files"]["memo.txt"]
    assert "Jane Roe" not in text and "555" not in text and re.search(r"\+1-\d{3}-\d{3}-\d{4}", text)
    assert approve("a", out["files"], [doc])["approved"]


def test_honeydata_pool_serves_each_set_once(tmp_path, monkeypatch):
    for n in ("a", "b"):
        (tmp_path / n).mkdir()
        (tmp_path / n / "memo.txt").write_text(f"set {n}")
    monkeypatch.setattr(cm, "HONEYDATA_POOL", str(tmp_path))
    assert cm.fetch_honeydata("victim1")[0] == {"memo.txt": "set a"}
    files, hd = cm.fetch_honeydata("victim1")
    assert files == {"memo.txt": "set b"} and hd["provider"] == "pool" and (tmp_path / "used-b").is_dir()
