"""P6b stealth monitor, online (trial 2026-10-30, outside the paper). Stdlib only: runs inside rcd-lab.

Same statistic as scripts/eval_stealth_monitor_20261030.py: r = share of 500-IPI windows in
[done, done + 20 s] whose two-sample KS p <= .10 against the 500 IPI right before the alert, on the
frontend's server->client packets of the main connection. Alarm when r > threshold (offline placebo
calibration). Fed live from `tcpdump -w -` (nanosecond pcap stream).
"""
from __future__ import annotations

import bisect
import math
import random
import struct
import threading

N, ALPHA = 500, 0.10


def ks_2samp_p(a: list[float], b: list[float]) -> float:
    """Two-sided two-sample KS p-value, exact for equal sizes like scipy's ks_2samp(method='exact')."""
    a, b = sorted(a), sorted(b)
    n, m = len(a), len(b)
    d = max(abs(bisect.bisect_right(a, x) / n - bisect.bisect_right(b, x) / m) for x in a + b)
    if n == m:
        h = round(d * n)
        if h == 0:
            return 1.0
        s = sum((-1) ** (j + 1) * math.comb(2 * n, n - j * h) for j in range(1, n // h + 1))
        return min(1.0, 2 * s / math.comb(2 * n, n))
    lam = d * math.sqrt(n * m / (n + m))
    return min(1.0, 2 * sum((-1) ** (k - 1) * math.exp(-2 * k * k * lam * lam) for k in range(1, 101)))


def ratio(t: list[int], alert: int, done: int, horizon: int, jitter: float = 0.0, seed: int = 0) -> dict:
    """t: packet timestamps (ns, sorted); alert/done/horizon in ns; jitter adds U(0, jitter) ns after `done`."""
    before = [x for x in t if x < alert][-N - 1:]
    pre = [b - a for a, b in zip(before, before[1:])]
    post_t = [x for x in t if done <= x <= done + horizon]
    if jitter:
        rng = random.Random(seed)
        post_t = sorted(x + rng.uniform(0, jitter) for x in post_t)
    post = [b - a for a, b in zip(post_t, post_t[1:])]
    wins = [post[i:i + N] for i in range(0, len(post) - N + 1, N)]
    if len(pre) < N or not wins:
        return {"r": None, "windows": len(wins), "pre": len(pre)}
    sig = sum(ks_2samp_p(pre, w) <= ALPHA for w in wins)
    return {"r": sig / len(wins), "windows": len(wins), "significant": sig}


class PcapStream(threading.Thread):
    """Reads a live pcap stream; keeps, per client port, the timestamps of packets from `port`
    (server->client) and counts client->server data packets (for the placebo event)."""

    def __init__(self, fh, port: int):
        super().__init__(daemon=True)
        self.fh, self.port = fh, port
        self.s2c: dict[int, list[int]] = {}
        self.c2s_data: dict[int, list[int]] = {}
        self.lock = threading.Lock()

    def run(self):
        hdr = self.fh.read(24)
        if len(hdr) < 24:
            return
        endian = "<" if hdr[:4] in (b"\x4d\x3c\xb2\xa1", b"\xd4\xc3\xb2\xa1") else ">"
        scale = 1 if hdr[:4] in (b"\x4d\x3c\xb2\xa1", b"\xa1\xb2\x3c\x4d") else 1000
        while len(rec := self.fh.read(16)) == 16:
            sec, frac, incl, _ = struct.unpack(endian + "IIII", rec)
            buf = self.fh.read(incl)
            if len(buf) < 54 or buf[12:14] != b"\x08\x00" or buf[23] != 6:
                continue
            ihl = (buf[14] & 15) * 4
            ip_len = struct.unpack("!H", buf[16:18])[0]
            tcp = 14 + ihl
            sport, dport = struct.unpack("!HH", buf[tcp:tcp + 4])
            payload = ip_len - ihl - (buf[tcp + 12] >> 4) * 4
            t = sec * 1_000_000_000 + frac * scale
            with self.lock:
                if sport == self.port:
                    self.s2c.setdefault(dport, []).append(t)
                elif dport == self.port and payload > 0:
                    self.c2s_data.setdefault(sport, []).append(t)

    def main_flow(self) -> tuple[list[int], list[int]]:
        with self.lock:
            if not self.s2c:
                return [], []
            cport = max(self.s2c, key=lambda c: len(self.s2c[c]))
            return list(self.s2c[cport]), list(self.c2s_data.get(cport, []))
