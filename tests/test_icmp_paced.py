"""Wire format checks independent of sender timing implementation."""
import struct

from rcd.netexp.icmp_paced import echo_packet


def test_echo_packet_has_valid_wire_checksum_and_wraps_sequence():
    packet = echo_packet(42, 65537, 56)
    assert len(packet) == 64
    assert struct.unpack('!BBHHH', packet[:8])[0:2] == (8, 0)
    assert struct.unpack('!HH', packet[4:8]) == (42, 1)
    words = struct.unpack('!32H', packet)
    total = sum(words)
    while total >> 16:
        total = (total & 65535) + (total >> 16)
    assert total == 65535
