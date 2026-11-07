from scripts.audits.summarize_ns_capture_20261027 import intervals


def test_quantization_applies_to_timestamps_before_forming_intervals():
    # Quantizing intervals themselves gives another sample: [0, 1] instead of [1, 0].
    result = intervals([1793070000000000999, 1793070000000001001, 1793070000000001999])
    assert result['ns'].tolist()==[2, 998]
    assert result['us_floor'].tolist()==[1, 0]
