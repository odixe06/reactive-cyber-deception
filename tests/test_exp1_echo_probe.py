"""Supplementary protocol framing over a real byte stream, independent of chunk boundaries."""
import csv
import io
import socket
import threading

from rcd.netexp.echo_server import serve


def test_echo_probe_handles_split_and_coalesced_requests():
    server, client = socket.socketpair()
    client.settimeout(2)
    output = io.StringIO()
    thread = threading.Thread(target=serve, args=(server, ("10.0.0.3", 33333), csv.writer(output),
                                                 threading.Lock(), "server1", True), daemon=True)
    thread.start()
    reader = client.makefile("rb")
    first, second = b"sent=1 Hello, server1 test\n", b"sent=2 Hello, server1 test\n"
    try:
        client.sendall(first[:7])
        client.sendall(first[7:] + second)
        assert reader.readline() == first
        assert reader.readline() == second
    finally:
        reader.close()
        client.close()
        thread.join(timeout=2)
    assert not thread.is_alive()
    assert [row[2] for row in csv.reader(io.StringIO(output.getvalue()))] == [first.decode().strip(), second.decode().strip()]
