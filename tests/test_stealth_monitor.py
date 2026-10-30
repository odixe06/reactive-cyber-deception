"""P6b online monitor (2026-10-30): stdlib KS equals scipy; the pcap stream keeps server->client times per flow."""
import io
import random
import struct

from scipy.stats import ks_2samp

from rcd.netexp.stealth_monitor import PcapStream, ks_2samp_p, ratio


def test_ks_matches_scipy_with_ties():
    rng = random.Random(3)
    for _ in range(50):
        a = [float(rng.randint(200, 260)) for _ in range(500)]
        b = [float(rng.randint(200, 262) + (rng.random() < .1) * rng.randint(0, 30)) for _ in range(500)]
        assert abs(ks_2samp(a, b).pvalue - ks_2samp_p(a, b)) < 1e-12


def test_ratio_needs_full_windows():
    t = list(range(0, 2_000_000, 1000))
    assert ratio(t, 400_000, 500_000, 10**9)["r"] is None  # < 500 IPI before the alert
    assert ratio(t, 1_000_000, 1_000_000, 10**9)["r"] == 0.0  # same constant spacing: never significant


def frame(sport, dport, payload):
    ip = struct.pack("!BBHHHBBH4s4s", 0x45, 0, 20 + 20 + payload, 0, 0, 64, 6, 0, bytes(4), bytes(4))
    tcp = struct.pack("!HHIIBBHHH", sport, dport, 0, 0, 5 << 4, 0x18, 0, 0, 0)
    return bytes(12) + b"\x08\x00" + ip + tcp


def test_pcap_stream_splits_directions():
    buf = io.BytesIO()
    buf.write(struct.pack("<IHHiIII", 0xa1b2c3d4, 2, 4, 0, 0, 96, 1))
    for i, (s, d, n) in enumerate([(8443, 40000, 100), (40000, 8443, 50), (40000, 8443, 0), (8443, 40001, 10)]):
        f = frame(s, d, n)
        buf.write(struct.pack("<IIII", 10, i, len(f), len(f)) + f)
    buf.seek(0)
    s = PcapStream(buf, 8443)
    s.run()
    assert s.s2c == {40000: [10_000_000_000], 40001: [10_000_003_000]} and s.c2s_data == {40000: [10_000_001_000]}
