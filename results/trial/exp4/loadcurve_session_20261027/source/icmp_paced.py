"""Trial ICMP source: absolute deadlines, skipped missed slots, no catch-up burst."""
import argparse
import json
import os
import signal
import socket
import struct
import time
from pathlib import Path


def checksum(data):
    if len(data) % 2:
        data += b'\0'
    total = sum(struct.unpack(f'!{len(data)//2}H', data))
    total = (total & 0xffff) + (total >> 16)
    total = (total & 0xffff) + (total >> 16)
    return (~total) & 0xffff


def echo_packet(identifier, sequence, payload_bytes):
    payload = b'R' * payload_bytes
    header = struct.pack('!BBHHH', 8, 0, 0, identifier, sequence % 65536)
    return struct.pack('!BBHHH', 8, 0, checksum(header+payload), identifier, sequence % 65536) + payload


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--target', required=True)
    ap.add_argument('--interval', type=float, required=True)
    ap.add_argument('--payload', type=int, default=56)
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    if args.interval <= 0 or not 0 <= args.payload <= 1400:
        ap.error('positive interval and payload 0..1400 required')
    stopped = False

    def stop(signum, frame):
        nonlocal stopped
        stopped = True

    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, stop)
    interval_ns = round(args.interval * 1e9)
    if interval_ns < 1:
        ap.error('interval must be at least 1 ns')
    started = time.monotonic_ns()
    sent = missed = late_sum = late_max = 0
    slot = 0
    # Send-only: replies are measured by the IDS collector, not this receive queue.
    with socket.socket(socket.AF_INET, socket.SOCK_RAW, socket.IPPROTO_ICMP) as sock:
        while not stopped:
            deadline = started + slot * interval_ns
            remaining = deadline - time.monotonic_ns()
            if remaining > 0:
                time.sleep(remaining / 1e9)
                continue
            now = time.monotonic_ns()
            skipped = (now - deadline) // interval_ns
            missed += skipped
            slot += skipped
            lateness = now - (started + slot * interval_ns)
            if stopped:
                break
            late_sum += lateness
            late_max = max(late_max, lateness)
            sock.sendto(echo_packet(os.getpid() & 0xffff, slot, args.payload), (args.target, 0))
            sent += 1
            slot += 1
    elapsed = (time.monotonic_ns()-started)/1e9
    args.out.write_text(json.dumps({'sent': sent, 'missed_slots': missed, 'elapsed_s': elapsed,
        'achieved_send_pps': sent/elapsed, 'interval_ns': interval_ns,
        'ip_bytes': 20+8+args.payload, 'wake_lateness_mean_ns': late_sum/max(sent, 1),
        'wake_lateness_max_ns': late_max, 'timer_slack_ns': Path('/proc/self/timerslack_ns').read_text().strip(),
        'replies_read': False, 'note': 'Collector validates requests/replies; sender RX queue is not a loss metric.'}, indent=2)+'\n')


if __name__ == '__main__':
    main()
