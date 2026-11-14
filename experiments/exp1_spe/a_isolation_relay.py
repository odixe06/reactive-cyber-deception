"""Opaque TCP relay: lab source IP selects independently owned private service."""
import argparse
import json
import selectors
import socket
import threading
import time

BACKENDS = {'10.0.0.3': '172.16.0.1', '10.0.0.5': '172.16.0.2'}


def relay(client, backend, record):
    peer, name, op, eof = None, None, None, {}
    try:
        peer = client.getpeername()
        client.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        backend.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        record({'t': time.time(), 'public_peer': peer, 'public_local': client.getsockname(),
                'private_peer': backend.getpeername(), 'private_local': backend.getsockname()})
        names = {client: 'client', backend: 'backend'}
        with selectors.DefaultSelector() as selected:
            selected.register(client, selectors.EVENT_READ, backend)
            selected.register(backend, selectors.EVENT_READ, client)
            while selected.get_map():
                for key, _ in selected.select():
                    name, op = names[key.fileobj], 'recv'
                    data = key.fileobj.recv(65536)
                    if data:
                        name, op = names[key.data], 'send'
                        key.data.sendall(data)
                    else:
                        eof[names[key.fileobj]] = time.time()
                        record({'t': eof[names[key.fileobj]], 'public_peer': peer, 'eof': names[key.fileobj]})
                        selected.unregister(key.fileobj)
                        name, op = names[key.data], 'shutdown'
                        key.data.shutdown(socket.SHUT_WR)
    except OSError as exc:
        record({'t': time.time(), 'error': repr(exc), 'public_peer': peer, 'socket': name, 'op': op,
                'client_eof_t': eof.get('client'), 'backend_eof_t': eof.get('backend')})
    finally:
        client.close()
        backend.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True)
    parser.add_argument('--port', type=int, default=4433)
    args = parser.parse_args()
    lock = threading.Lock()
    with open(args.out, 'w') as fh, socket.socket() as listener:
        def record(value):
            with lock:
                fh.write(json.dumps(value) + '\n')
                fh.flush()
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind(('10.0.0.1', args.port))
        listener.listen()
        while True:
            client, peer = listener.accept()
            if peer[0] not in BACKENDS:
                record({'t': time.time(), 'rejected_source': peer})
                client.close()
                continue
            try:
                backend = socket.create_connection((BACKENDS[peer[0]], args.port), timeout=10)
                backend.settimeout(None)
            except OSError as exc:
                record({'t': time.time(), 'connect_error': repr(exc), 'public_peer': peer})
                client.close()
                continue
            threading.Thread(target=relay, args=(client, backend, record), daemon=True).start()


if __name__ == '__main__':
    main()
