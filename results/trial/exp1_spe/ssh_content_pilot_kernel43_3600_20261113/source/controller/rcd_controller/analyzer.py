"""IDS Analyzer (paper §3.1): classify an alert by the compromised CIA pillar.

Classification uses the rule message, not the signature id: Ryu's snortlib unpacks Snort's
native-endian, padded Alertpkt struct with network byte order and no padding, so `event.sig_id`
arrives garbled. Priority: exact message in the config map, then a `RCD-<C|I|A>` message prefix,
then the configured default.
"""
from __future__ import annotations

import re

PILLARS = {"C": "confidentiality", "I": "integrity", "A": "availability"}
_PREFIX = re.compile(r"^RCD-([CIA])\b")


class Analyzer:
    def __init__(self, msg_map: dict, default: str = "C"):
        self.msg_map = dict(msg_map)
        self.default = default

    def classify(self, msg: str) -> str:
        if msg in self.msg_map:
            return self.msg_map[msg]
        m = _PREFIX.match(msg)
        return m.group(1) if m else self.default
