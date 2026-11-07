"""Packet interval identities must survive unknown clock offsets and reject gaps."""
import numpy as np
import pytest

from scripts.audits.audit_mqtt_intervals_20261027 import components, validate_stream


def test_components_recover_known_jitter_and_ignore_absolute_capture_offsets():
    args = [[0, 10, 20], [0, 12, 21], [1, 15, 24], [100, 115, 126], [200, 220, 228]]
    result = components(*args)
    assert result['scheduler_delta'].tolist() == [2, -1]
    assert result['publish_to_write_delta'].tolist() == [2, 0]
    assert result['write_to_a1_delta'].tolist() == [1, 2]
    assert result['a1_to_front_delta'].tolist() == [5, -3]
    shifted = components(*args[:3], np.array(args[3])+10**12, np.array(args[4])+10**12)
    assert all(np.array_equal(result[k], shifted[k]) for k in result)


def test_sequence_gate_handles_wrap_but_rejects_missing_or_reordered_payload():
    validate_stream([2**32-1026, 0, 1026], [1026]*3)
    for sequences in [[1, 2053], [1027, 1], [1, 1]]:
        with pytest.raises(AssertionError): validate_stream(sequences, [1026]*len(sequences))
