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
