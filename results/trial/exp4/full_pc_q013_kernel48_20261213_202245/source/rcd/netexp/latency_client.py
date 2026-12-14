"""Attacker-side probe for Exp1/Exp2/Exp4: request/response over one TCP connection.

Sends `sent=<i> Hello, server1 test` (authors' client.py), waits for the reply and records the
round-trip time of every message, i.e. the latency the attacker perceives. Message i is the i-th
PSH/ACK packet from client to server, so the Snort rule fires at i = 100 (and 200, ...).

    python3 latency_client.py --server 10.0.0.1 --count 300 --out rtt.csv
Stdlib only (runs inside Mininet hosts).
"""
import argparse
import csv
import socket
import time


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", default="10.0.0.1")
    ap.add_argument("--port", type=int, default=11111)
    ap.add_argument("--count", type=int, default=300)
    ap.add_argument("--interval", type=float, default=0.0, help="pause after each reply (s)")
    ap.add_argument("--start-at", type=float, default=0.0, help="unix time to start (synchronises attackers)")
    ap.add_argument("--timeout", type=float, default=10.0)
    ap.add_argument("--out", required=True)
    ap.add_argument("--echo-lines", action="store_true", help="supplementary ID probe; read one complete echoed line")
    a = ap.parse_args()
    for attempt in range(5):
        try:
            s = socket.create_connection((a.server, a.port), timeout=a.timeout)
            break
        except OSError as e:
            err = e
    else:
        with open(a.out, "w", newline="") as fh:
            csv.writer(fh).writerows([["i", "t_send", "rtt_ms", "reply"], [0, f"{time.time():.6f}", "", f"CONNECT_FAILED {err}"]])
        return
    s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    reader = s.makefile("rb") if a.echo_lines else None
    while time.time() < a.start_at:
        time.sleep(0.001)
    with open(a.out, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["i", "t_send", "rtt_ms", "reply"])
        for i in range(1, a.count + 1):
            t0 = time.time()
            monotonic_start = time.perf_counter()
            s.sendall((f"sent={i} Hello, server1 test" + ("\n" if a.echo_lines else "")).encode())
            try:
                reply = reader.readline(4096) if reader else s.recv(4096)
            except socket.timeout:
                w.writerow([i, f"{t0:.6f}", "", "TIMEOUT"])
                break
            rtt = (time.perf_counter() - monotonic_start) * 1000
            reply_text = reply.decode(errors="replace")
            if a.echo_lines:
                if reply.endswith(b"\n"):
                    reply_text = reply_text.removesuffix("\n")
                elif reply:
                    reply_text = "FRAMING_ERROR " + reply_text
            w.writerow([i, f"{t0:.6f}", f"{rtt:.3f}", reply_text])
            if not reply:
                break
            if a.interval:
                time.sleep(a.interval)
    if reader:
        reader.close()
    s.close()


if __name__ == "__main__":
    main()
