from rcd.netexp.analyze_exp1_integrity import timestamp_clock


def test_timestamp_metric_learns_rate_and_unwraps_counter():
    # 2 kHz clock, wrapped 32-bit counter, a +6 ms clock offset after the cut.
    points = [(i/10, (2**32-5000 + i*200 + (12 if i >= 110 else 0)) % 2**32) for i in range(250)]
    result = timestamp_clock(points, [10], [10.1])
    assert abs(result["timestamp_pre_rate_hz"]-2000) < .001
    assert abs(result["timestamp_clock_residual_abs_max_ms"]-6) < .001


def test_missing_timestamp_after_cut_is_unknown():
    points = [(i/10, i*100) for i in range(90)]
    result = timestamp_clock(points, [10], [10.1])
    assert result["timestamp_phase_residual_ms"] == [None]
    assert result["timestamp_clock_residual_abs_max_ms"] is None
