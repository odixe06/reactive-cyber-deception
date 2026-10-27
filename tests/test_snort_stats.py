from rcd.netexp.snort_stats import daq_stats


def test_missing_daq_stats_is_unknown_even_with_protocol_drop_count():
    assert daq_stats('Protocol Statistics\nDropped: 0\n')['known'] is False


def test_last_daq_snapshot_is_selected_without_decoding_counters():
    text = 'Packet I/O Totals:\nReceived: 10\nAnalyzed: 9\nDropped: 1\n===\n'
    text += 'Packet I/O Totals:\nReceived: 30\nAnalyzed: 27\nDropped: 3 (10%)\n===\nDropped: 999\n'
    assert daq_stats(text)['counters'] == {'received': 30, 'analyzed': 27, 'dropped': 3}


def test_incomplete_final_snapshot_does_not_become_zero_drop():
    assert daq_stats('Packet I/O Totals:\nReceived: 10\n')['known'] is False
