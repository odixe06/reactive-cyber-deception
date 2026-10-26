import struct

import dpkt
import numpy as np
import pytest

from rcd.netexp import analyze_exp1_tls as A


@pytest.mark.parametrize('resolution,subseconds', [
    (1000000, [123456, 123457, 123458, 123459]),
    (1000000000, [123456000, 123456100, 123456400, 123456500]),
])
def test_ks_intervals_preserve_native_pcap_ticks(tmp_path, resolution, subseconds):
    magic = 0xa1b2c3d4 if resolution == 1000000 else 0xa1b23c4d
    tcp = dpkt.tcp.TCP(sport=8443, dport=40000, flags=dpkt.tcp.TH_ACK, data=b'x')
    ip = dpkt.ip.IP(src=b'\x0a\x00\x00\x01', dst=b'\x0a\x00\x00\x03', p=6, data=tcp)
    ip.len = len(ip)
    frame = bytes(dpkt.ethernet.Ethernet(src=b'\x01'*6, dst=b'\x03'*6, type=0x0800, data=ip))
    with (tmp_path/'a1.pcap').open('wb') as fh:
        fh.write(struct.pack('<IHHIIII', magic, 2, 4, 0, 0, 65535, 1))
        for tick in subseconds:
            fh.write(struct.pack('<IIII', 1792980000, tick, len(frame), len(frame)))
            fh.write(frame)
    actual = A.window(tmp_path, 'h2', 0, .001)['ipi']
    expected = np.diff(np.array(subseconds, dtype=np.int64)) / resolution
    np.testing.assert_array_equal(actual, expected)
