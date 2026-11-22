"""Request/response TCP server of the authors' testbed (server.py), multi-connection.

Victim and honey run the same program with the same reply text, as a clone would; each logs
which messages it received so the redirection point can be verified server-side.

    python3 echo_server.py --bind 10.0.0.1 --port 11111 --log /work/results/.../victim.csv
Stdlib only (runs inside Mininet hosts).
"""
import argparse
import csv
import socket
import threading
import time


def serve(conn, addr, writer, lock, name, echo_lines=False):
    with conn:
        pending = b""
        while True:
            data = conn.recv(4096)
            if not data:
                break
            if echo_lines:
                pending += data
                while b"\n" in pending:
                    line, pending = pending.split(b"\n", 1)
                    conn.sendall(line + b"\n")
                    with lock:
                        writer.writerow([f"{time.time():.6f}", f"{addr[0]}:{addr[1]}", line.decode(errors="replace")])
                continue
            conn.sendall(b"Hello, %s! This is %s" % (addr[0].encode(), name.encode()))
            with lock:
                writer.writerow([f"{time.time():.6f}", f"{addr[0]}:{addr[1]}", data.decode(errors="replace")])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bind", default="0.0.0.0")
    ap.add_argument("--port", type=int, default=11111)
    ap.add_argument("--name", default="server1")
    ap.add_argument("--log", required=True)
    ap.add_argument("--echo-lines", action="store_true", help="supplementary ID probe; newline-framed echo")
    a = ap.parse_args()
    fh = open(a.log, "a", newline="", buffering=1)
    writer, lock = csv.writer(fh), threading.Lock()
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind((a.bind, a.port))
    s.listen(64)
    while True:
        conn, addr = s.accept()
        threading.Thread(target=serve, args=(conn, addr, writer, lock, a.name, a.echo_lines), daemon=True).start()


if __name__ == "__main__":
    main()
