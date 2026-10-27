"""Continuous MQTT feed for Exp1 §4.2.3: QoS 0 publishes at a fixed rate on one TCP connection.

    python3 mqtt_feed.py --host 10.0.0.1 --rate 150 --size 1000 --seconds 58
150 msg/s x 1000 B ~ 1.2 Mbit/s, the MQTT throughput of the paper's Table 2. Runs inside a Mininet
host (paho-mqtt 1.6 from the lab image).
"""
import argparse
import json
import socket
import time

import paho.mqtt.client as mqtt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="10.0.0.1")
    ap.add_argument("--rate", type=float, default=150.0)
    ap.add_argument("--size", type=int, default=1000)
    ap.add_argument("--seconds", type=float, default=58.0)
    ap.add_argument("--nodelay", action="store_true", help="trial: disable Nagle on MQTT publisher TCP socket")
    ap.add_argument("--single-loop", action="store_true", help="trial: publish and service network in the same thread")
    ap.add_argument("--timing-out", help="trial: buffered publish/socket-write timing CSV")
    a = ap.parse_args()
    c = mqtt.Client(client_id="sensor-feed-01", clean_session=True)

    def socket_open(client, userdata, sock):
        before = sock.getsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY)
        if a.nodelay:
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        after = sock.getsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY)
        if a.nodelay and after != 1:
            raise RuntimeError("TCP_NODELAY not applied")
        print(json.dumps({"event": "publisher_socket", "nodelay_requested": a.nodelay,
                          "before": before, "after": after, "rate": a.rate, "size": a.size}), flush=True)

    c.on_socket_open = socket_open
    trace = None
    if a.timing_out:
        from mqtt_timing import PublishTrace
        trace = PublishTrace(c)
    c.connect(a.host, 1883, keepalive=30)
    if not a.single_loop:
        c.loop_start()
    payload = b"x" * a.size
    t0, n = time.time(), 0
    perf0 = time.perf_counter_ns()
    while time.time() - t0 < a.seconds:
        if a.single_loop:
            c.loop(timeout=0.0)
        if trace:
            trace.record("publish_start", index=n, deadline_ns=perf0 + round(n * 1e9 / a.rate))
        message = c.publish("plant/line1/telemetry", payload, qos=0)
        if trace:
            trace.record("publish_return", index=n, mid=message.mid, rc=message.rc)
        n += 1
        time.sleep(max(0.0, t0 + n / a.rate - time.time()))
    if not a.single_loop:
        c.loop_stop()
    c.disconnect()
    if trace:
        trace.save(a.timing_out)
    print(f"published {n} messages in {time.time() - t0:.1f} s")


if __name__ == "__main__":
    main()
