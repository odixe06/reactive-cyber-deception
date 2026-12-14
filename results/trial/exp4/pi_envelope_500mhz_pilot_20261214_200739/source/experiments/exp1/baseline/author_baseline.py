"""Paper Exp1 adapter around unmodified, pinned author TCP migration code.

Adaptations: per-flow scope (Algorithm 1), client output port (two attackers),
repeat-alert policy (one/two versus seq), and instrumentation. SYN/replay/reset/
sequence rewriting and options behavior remain the author's implementations.
No calls to the rebuild's Flow/Handover/Translator logic.
"""
import array
import hashlib
import importlib.util
import json
import os
import re
from pathlib import Path
import sys

import yaml
from ryu.controller import ofp_event
from ryu.controller.handler import MAIN_DISPATCHER, set_ev_cls
from ryu.lib import hub, snortlib
from ryu.lib.packet import packet, ipv4, tcp, ethernet

from .app import Recorder  # instrumentation only; no rebuild forwarding/state logic

SOURCE = Path(os.environ.get("RCD_AUTHOR_SOURCE", "/author"))
MANIFEST = json.loads(Path(__file__).with_name("author_source_manifest.json").read_text())
for filename in ("tcp_redirection.py", "tcp_util.py"):
    if hashlib.sha256((SOURCE / filename).read_bytes()).hexdigest() != MANIFEST["files"][filename]:
        raise RuntimeError(f"Author source mismatch: {filename}")
sys.path.insert(0, str(SOURCE))
spec = importlib.util.spec_from_file_location("exp1_author_original", SOURCE / "tcp_redirection.py")
original = importlib.util.module_from_spec(spec)
spec.loader.exec_module(original)


class AuthorBaseline(original.TcpMigrationDp):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        cfg = yaml.safe_load(Path(os.environ["RCD_CONFIG"]).read_text())
        self.repeat = cfg.get("on_repeat_alert", "ignore")
        self.react_enabled = cfg.get("react", True)
        self.scopes = {}
        self.counts = {}
        self.active_key = None
        self.rec = Recorder(Path(cfg.get("metrics_dir", "/data/metrics")), .2)
        hub.spawn(self.rec.run)
        self.rec.event("baseline_source", commit=MANIFEST["commit"], repeat=self.repeat)

    @staticmethod
    def key(pkt):
        ip, t = pkt.get_protocol(ipv4.ipv4), pkt.get_protocol(tcp.tcp)
        if not (ip and t):
            return None
        if ip.dst == "10.0.0.1":
            return ip.dst, t.dst_port, ip.src, t.src_port
        if ip.src == "10.0.0.1":
            return ip.src, t.src_port, ip.dst, t.dst_port
        return None

    def dispatch(self, key, callback):
        scope = self.scopes.setdefault(key, {
            "tcp_connections": {}, "tcp_connections_migrated": {},
            "first_migration": 0, "migration_control": 0, "control": 0,
            "backend_ports_migrated": [],
        })
        for name, value in scope.items():
            setattr(self, name, value)
        self.active_key = key
        try:
            return callback()
        finally:
            for name in scope:
                scope[name] = getattr(self, name)
            self.active_key = None

    @set_ev_cls(ofp_event.EventOFPPacketIn, MAIN_DISPATCHER)
    def packet_in_handler(self, ev):
        self.rec.packet_in += 1
        pkt = packet.Packet(ev.msg.data)
        key = self.key(pkt)
        if key is None:
            result = super().packet_in_handler(ev)
            # The paper's saturation workload uses working ICMP connections.
            # Upstream only implements TCP/ARP; complete ordinary L2 ICMP forwarding,
            # still PacketIn/PacketOut per packet, without caching or offload.
            ip = pkt.get_protocol(ipv4.ipv4)
            if ip and ip.proto == 1 and ev.msg.match["in_port"] != 2:
                eth = pkt.get_protocol(ethernet.ethernet)
                port = self.mac_to_port.get(ev.msg.datapath.id, {}).get(eth.dst)
                if port is not None:
                    self.send_packet_out(ev.msg.datapath, out_port=port, pkt=pkt)
            return result
        ip, t = pkt.get_protocol(ipv4.ipv4), pkt.get_protocol(tcp.tcp)
        if ip.dst == "10.0.0.1" and t.bits == tcp.TCP_PSH | tcp.TCP_ACK:
            self.counts[key] = self.counts.get(key, 0) + 1
        return self.dispatch(key, lambda: super(AuthorBaseline, self).packet_in_handler(ev))

    @set_ev_cls(snortlib.EventAlert, MAIN_DISPATCHER)
    def alert_handler(self, ev):
        pkt = packet.Packet(array.array("B", ev.msg.pkt))
        key = self.key(pkt)
        if key is None:
            return
        t = pkt.get_protocol(tcp.tcp)
        msg = ev.msg.alertmsg[0].decode(errors="replace").strip("\x00 ")
        request_id = re.search(rb"sent=(\d+) Hello, server1 test", bytes(pkt.protocols[-1])) if isinstance(pkt.protocols[-1], (bytes, bytearray)) else None
        self.rec.event("alert", key, msg=msg, c2s_pkts=self.counts.get(key, 0), alert_seq=t.seq, alert_ack=t.ack,
                       alert_request_id=int(request_id[1]) if request_id else None)

        def act():
            if not self.react_enabled:
                return
            if self.first_migration and self.repeat == "ignore":
                self.rec.event("repeat_ignored", key)
                return
            self.rec.event("handover_start", key, c2s_pkts=self.counts.get(key, 0),
                           port=1 if self.first_migration else 2, reason="restore" if self.first_migration else "redirect")
            return super(AuthorBaseline, self).alert_handler(ev)

        return self.dispatch(key, act)

    def tcp_migrate_handle_synack(self, datapath, tcp_conn, tcp_conn_migrated):
        result = super().tcp_migrate_handle_synack(datapath, tcp_conn, tcp_conn_migrated)
        self.rec.event("handover_done", self.active_key, port=1 if self.migration_control else 2)
        return result

    def send_packet_out(self, datapath, buffer_id=None, in_port=None, actions=None, out_port=None, pkt=None):
        # Author hardcodes reverse payload to port3; Fig.3/Algorithm1 allow N clients.
        if out_port == 3 and actions is None and pkt is not None:
            parsed = pkt if isinstance(pkt, packet.Packet) else packet.Packet(pkt)
            eth = parsed.get_protocol(ethernet.ethernet)
            ip = parsed.get_protocol(ipv4.ipv4)
            if ip and ip.src == "10.0.0.1":
                out_port = self.mac_to_port.get(datapath.id, {}).get(eth.dst, out_port)
        return super().send_packet_out(datapath, buffer_id, in_port, actions, out_port, pkt)
