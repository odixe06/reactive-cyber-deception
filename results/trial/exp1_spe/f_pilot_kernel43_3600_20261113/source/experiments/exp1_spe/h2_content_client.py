#!/usr/bin/env python3
"""HTTP/2 client that keeps reading on one TLS connection and logs a hash of every response body."""
import argparse
import csv
import hashlib
import socket
import ssl
import time

import h2.config
import h2.connection
import h2.events
import h2.settings

WINDOW = 2**24


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--host", default="10.0.0.1")
    ap.add_argument("--port", type=int, default=8443)
    ap.add_argument("--path", default="/blob.bin")
    ap.add_argument("--streams", type=int, default=16)
    ap.add_argument("--seconds", type=float, required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.check_hostname, ctx.verify_mode = False, ssl.CERT_NONE
    ctx.set_alpn_protocols(["h2"])
    sock = ctx.wrap_socket(socket.create_connection((a.host, a.port)), server_hostname="files.corp.local")
    sock.settimeout(1)
    conn = h2.connection.H2Connection(h2.config.H2Configuration(client_side=True))
    conn.initiate_connection()
    conn.update_settings({h2.settings.SettingCodes.INITIAL_WINDOW_SIZE: WINDOW})
    conn.increment_flow_control_window(WINDOW)
    sock.sendall(conn.data_to_send())
    headers = [(":method", "GET"), (":scheme", "https"), (":authority", "files.corp.local"), (":path", a.path)]
    pending, end = {}, time.time() + a.seconds

    def request():
        stream = conn.get_next_available_stream_id()
        conn.send_headers(stream, headers, end_stream=True)
        pending[stream] = {"t": time.time(), "hash": hashlib.sha256(), "size": 0, "status": ""}

    with open(a.out, "w", newline="") as fh:
        log = csv.writer(fh)
        log.writerow(["t_request", "t_done", "stream", "status", "size", "sha256"])
        for _ in range(a.streams):
            request()
        sock.sendall(conn.data_to_send())
        while pending and time.time() < end + 10:
            try:
                data = sock.recv(65536)
            except socket.timeout:
                continue
            if not data:
                log.writerow([time.time(), time.time(), 0, "closed", 0, ""])
                break
            for ev in conn.receive_data(data):
                if isinstance(ev, h2.events.ResponseReceived):
                    pending[ev.stream_id]["status"] = dict(ev.headers).get(b":status", b"").decode()
                elif isinstance(ev, h2.events.DataReceived):
                    r = pending[ev.stream_id]
                    r["hash"].update(ev.data)
                    r["size"] += len(ev.data)
                    conn.acknowledge_received_data(ev.flow_controlled_length, ev.stream_id)
                elif isinstance(ev, h2.events.StreamEnded):
                    r = pending.pop(ev.stream_id)
                    log.writerow([r["t"], time.time(), ev.stream_id, r["status"], r["size"], r["hash"].hexdigest()])
                    if time.time() < end:
                        request()
                elif isinstance(ev, (h2.events.StreamReset, h2.events.ConnectionTerminated)):
                    log.writerow([time.time(), time.time(), getattr(ev, "stream_id", 0),
                                  f"{type(ev).__name__}:{getattr(ev, 'error_code', '')}", 0, ""])
                    pending.pop(getattr(ev, "stream_id", 0), None)
            sock.sendall(conn.data_to_send())


if __name__ == "__main__":
    main()
