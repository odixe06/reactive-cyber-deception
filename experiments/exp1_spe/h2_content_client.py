#!/usr/bin/env python3
"""HTTP/2 client that keeps reading on one TLS connection and logs a hash of every response body."""
import argparse
import csv
import hashlib
from pathlib import Path
import socket
import ssl
import time

import h2.config
import h2.connection
import h2.events
import h2.exceptions
import h2.settings

WINDOW = 2**24


def run_session(sock, streams, seconds, out, path="/blob.bin"):
    conn = h2.connection.H2Connection(h2.config.H2Configuration(client_side=True))
    conn.initiate_connection()
    conn.update_settings({h2.settings.SettingCodes.INITIAL_WINDOW_SIZE: WINDOW})
    conn.increment_flow_control_window(WINDOW)
    sock.sendall(conn.data_to_send())
    headers = [(":method", "GET"), (":scheme", "https"), (":authority", "files.corp.local"), (":path", path)]
    pending, end = {}, time.time() + seconds
    reason = "deadline"
    with open(out, "w", newline="") as fh, Path(out).with_suffix('.requests.csv').open('w', newline='') as attempted:
        log, requests = csv.writer(fh), csv.writer(attempted)
        log.writerow(["t_request", "t_done", "stream", "status", "size", "sha256"])
        requests.writerow(['t_request', 'stream'])

        def request():
            stream = conn.get_next_available_stream_id()
            conn.send_headers(stream, headers, end_stream=True)
            pending[stream] = {"t": time.time(), "hash": hashlib.sha256(), "size": 0, "status": ""}
            requests.writerow([pending[stream]['t'], stream])
            attempted.flush()  # preserve attempts even if the client is later killed

        def finish(stream, status):
            r = pending.pop(stream)
            log.writerow([r['t'], time.time(), stream, status, r['size'], r['hash'].hexdigest()])
            fh.flush()

        try:
            for _ in range(streams):
                request()
            sock.sendall(conn.data_to_send())
            while pending and time.time() < end + 10:
                try:
                    data = sock.recv(65536)
                except socket.timeout:
                    continue
                if not data:
                    reason = 'closed'
                    break
                terminated = False
                for ev in conn.receive_data(data):
                    if isinstance(ev, h2.events.ResponseReceived):
                        pending[ev.stream_id]["status"] = dict(ev.headers).get(b":status", b"").decode()
                    elif isinstance(ev, h2.events.DataReceived):
                        r = pending[ev.stream_id]
                        r["hash"].update(ev.data)
                        r["size"] += len(ev.data)
                        conn.acknowledge_received_data(ev.flow_controlled_length, ev.stream_id)
                    elif isinstance(ev, h2.events.StreamEnded):
                        finish(ev.stream_id, pending[ev.stream_id]['status'])
                        if time.time() < end:
                            request()
                    elif isinstance(ev, h2.events.StreamReset):
                        finish(ev.stream_id, f'StreamReset:{ev.error_code}')
                    elif isinstance(ev, h2.events.ConnectionTerminated):
                        reason = f'ConnectionTerminated:{ev.error_code}'
                        terminated = True
                if terminated:
                    break
                sock.sendall(conn.data_to_send())
        except (OSError, h2.exceptions.H2Error) as exc:
            reason = type(exc).__name__
            raise
        finally:
            for stream in list(pending):
                finish(stream, reason)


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
    with ctx.wrap_socket(socket.create_connection((a.host, a.port)), server_hostname="files.corp.local") as sock:
        sock.settimeout(1)
        run_session(sock, a.streams, a.seconds, a.out, a.path)


if __name__ == "__main__":
    main()
