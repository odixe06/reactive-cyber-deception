"""Opt-in MQTT timing probes; buffer events and write after traffic finishes."""
import csv
import threading
import time


class PublishTrace:
    def __init__(self, client):
        self.events = []
        original = client._sock_send

        def send(data):
            started = time.perf_counter_ns()
            sent = original(data)
            self.record("socket_write", start_ns=started, size=len(data), sent=sent,
                        packet_type=int(data[0]) >> 4 if data else None)
            return sent

        client._sock_send = send
        client.on_publish = lambda client, userdata, mid: self.record("publish_done", mid=mid)

    def record(self, event, **fields):
        self.events.append({"event": event, "t_ns": time.perf_counter_ns(),
                            "thread": threading.get_ident(), **fields})

    def save(self, path):
        fields = sorted({key for row in self.events for key in row})
        with open(path, "w", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=fields)
            writer.writeheader()
            writer.writerows(sorted(self.events, key=lambda row: row["t_ns"]))
