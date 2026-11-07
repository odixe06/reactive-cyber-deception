"""Byte-level joins must retain coalesced messages and reject missing TCP bytes."""
import pytest

from scripts.audits.audit_mqtt_byte_offsets_20261027 import completion_indices


def test_split_coalesced_and_control_bytes_across_sequence_wrap():
    # CONNECT28, PUB1026, PING2, PUB1026, PUB1026; first PUB split across frames.
    lengths=[28,600,1454,1026]
    seq=[(2**32-100+sum(lengths[:i]))%2**32 for i in range(4)]
    indices,covered=completion_indices(seq,lengths,[1054,2082,3108])
    assert indices.tolist()==[2,2,3]
    assert covered.tolist()==[True,True,True]


def test_capture_tail_is_reported_and_gap_is_rejected():
    indices,covered=completion_indices([10,38],[28,1026],[1054,2080])
    assert indices.tolist()==[1,2]
    assert covered.tolist()==[True,False]
    for seq in [[10,39],[10,10],[38,10]]:
        with pytest.raises(AssertionError):completion_indices(seq,[28,1026],[1054])
