"""QoS0 publish + receiver witness on one MQTT3.1.1 connection; no reconnect."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import struct
import threading
import time
import uuid

import paho.mqtt.client as mqtt

TOPIC = 'plant/line1/telemetry'
HEADER = struct.Struct('!4s16sQ32s')
SIZE = 1000


def payload(nonce, index):
    seed = bytes.fromhex(nonce) + index.to_bytes(8, 'big')
    body = (hashlib.sha256(seed).digest() * 32)[:SIZE - HEADER.size]
    return HEADER.pack(b'RCD1', bytes.fromhex(nonce), index, hashlib.sha256(body).digest()) + body


def decode(data):
    if len(data) != SIZE:
        return '', -1, 'wrong_size'
    magic, nonce, index, checksum = HEADER.unpack(data[:HEADER.size])
    status = 'ok' if magic == b'RCD1' and checksum == hashlib.sha256(data[HEADER.size:]).digest() else 'corrupt'
    return nonce.hex(), index, status


def run(host, port, seconds, rate, out, drain=5):
    out = Path(out)
    nonce = uuid.uuid4().hex
    state = {'nonce': nonce, 'role': 'publisher_and_subscriber_same_connection', 'topic': TOPIC,
             'size': SIZE, 'rate': rate, 'seconds': seconds, 'drain_s': drain,
             'protocol': 'MQTT3.1.1/plain TCP, same transport as baseline',
             'events': [], 'attempted': 0, 'received': 0, 'closing': False}
    ready, received = threading.Event(), set()
    client = mqtt.Client(client_id='sensor-feed-01', clean_session=True, reconnect_on_failure=False)
    with (out / 'mqtt.attempts.csv').open('w', buffering=1) as attempts, \
         (out / 'mqtt.enqueued.csv').open('w', buffering=1) as enqueued, \
         (out / 'mqtt.received.csv').open('w', buffering=1) as witness:
        aw, ew, rw = (csv.writer(fh) for fh in (attempts, enqueued, witness))
        aw.writerow(['t_attempt', 'index', 'nonce', 'size', 'sha256'])
        ew.writerow(['t_return', 'index', 'mid', 'rc'])
        rw.writerow(['t_receive', 'index', 'nonce', 'size', 'sha256', 'status', 'topic', 'qos', 'retain'])

        def event(kind, **detail):
            state['events'].append({'event': kind, 't': time.time(), **detail})

        def connected(c, userdata, flags, rc):
            event('connack', rc=rc)
            if rc == 0:
                result, mid = c.subscribe(TOPIC, qos=0)
                event('subscribe', rc=result, mid=mid)

        def subscribed(c, userdata, mid, granted):
            event('suback', mid=mid, granted=list(granted))
            if list(granted) == [0]:
                ready.set()

        def message(c, userdata, msg):
            token, index, status = decode(msg.payload)
            rw.writerow([time.time(), index, token, len(msg.payload), hashlib.sha256(msg.payload).hexdigest(),
                         status, msg.topic, msg.qos, int(msg.retain)])
            if token == nonce and status == 'ok':
                received.add(index)
            state['received'] += 1

        def opened(c, userdata, sock):
            event('socket_open', local=list(sock.getsockname()), peer=list(sock.getpeername()))

        client.on_connect, client.on_subscribe, client.on_message = connected, subscribed, message
        client.on_socket_open = opened
        client.on_disconnect = lambda c, u, rc: event('disconnect', rc=rc, closing=state['closing'])
        try:
            client.connect(host, port, keepalive=30)
            client.loop_start()
            if not ready.wait(10):
                raise RuntimeError('SUBACK not received; no publishes, no retry')
            start = time.monotonic()
            state['publish_start'] = time.time()
            count = round(seconds * rate)
            for index in range(count):
                time.sleep(max(0, start + index / rate - time.monotonic()))
                data = payload(nonce, index)
                aw.writerow([time.time(), index, nonce, len(data), hashlib.sha256(data).hexdigest()])
                state['attempted'] += 1
                info = client.publish(TOPIC, data, qos=0, retain=False)
                ew.writerow([time.time(), index, info.mid, info.rc])
            state['publish_end'] = time.time()
            deadline = time.monotonic() + drain
            while len(received) < count and time.monotonic() < deadline:
                time.sleep(.02)
        except Exception as exc:
            state['error'] = repr(exc)
        finally:
            state['closing'] = True
            client.disconnect()
            client.loop_stop()
    state['finished_at'] = time.time()
    (out / 'mqtt_client.json').write_text(json.dumps(state, indent=2) + '\n')
    print(json.dumps(state), flush=True)
    # Delivery is evaluated independently, not inferred from queue success/exit0.
    return int('error' in state)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', default='10.0.0.1')
    parser.add_argument('--port', type=int, default=1883)
    parser.add_argument('--seconds', type=float, default=58)
    parser.add_argument('--rate', type=float, default=150)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    raise SystemExit(run(args.host, args.port, args.seconds, args.rate, args.out))
