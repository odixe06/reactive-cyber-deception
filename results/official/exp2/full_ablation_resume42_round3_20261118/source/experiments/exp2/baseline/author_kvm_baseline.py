"""Paper Exp2 baseline: unmodified, pinned author KVM TCP migration code plus a thin adapter.

Order of authority (user, 2026-11-16): paper build -> author repository -> adapter only
where neither can run. SYN/RST/replay, sequence rewriting, option handling, port numbers
(victim 1, honey 2, client 3, Snort 4) and the blocking alert handler are the authors'.

Adapter, each item because the published code cannot run or contradicts the paper:
- create_machine: the repository calls libvirt with empty name/image/MAC and then sleeps a
  fixed 15 s. The paper clones the victim machine image and redirects once the instance
  is operational (KPI#2), so the clone manager boots the CoW clone (2048 MiB, 1 vCPU, as in
  the authors' XML) and returns at readiness.
- esperar: called at TCP packets 23/65/91 but never defined; the paper has no such wait.
  Defined as an immediate release so those packets are forwarded instead of crashing.
- ARP request from the honeypot (port 2): the authors send every frame with an unknown destination
  to port 1 only, so a freshly booted clone cannot resolve the client and never answers the
  migration SYN (verified 2026-11-16, docs/findings.md). The request is delivered to the client
  port 3 instead; ARP replies already reach ports 1 and 2 through the authors' own branch.
- Pure ACK before data on the migrated flow: the authors' sequence rewriting swaps its seq/ack
  state only when a pure ACK from one side precedes that side's data (ACK, then PSH/ACK). The lab
  client and clone usually piggyback the ACK on the data, which leaves the state unswapped and the
  next segment invalid (25/125 requests lost, docs/findings.md). When a PSH/ACK arrives after the
  handover without that pure ACK, the adapter first passes an ACK-only copy (same seq/ack, no
  payload) through the authors' handler. Their rewriting itself is untouched (user, 2026-11-16).
- libvirt: imported at module level, absent from the controller image; stubbed, never called.
- Instrumentation (events, counters) and the no-redirect control switch.
"""
import array
import hashlib
import importlib.util
import json
import os
import re
from pathlib import Path
import sys
import types
import urllib.request

import yaml
from ryu.controller import ofp_event
from ryu.controller.handler import MAIN_DISPATCHER, set_ev_cls
from ryu.lib import hub, snortlib
from ryu.lib.packet import arp, ethernet, packet, ipv4, tcp

from .app import Recorder  # instrumentation only; no rebuild forwarding/state logic

SOURCE = Path(os.environ.get("RCD_AUTHOR_KVM_SOURCE", "/author-kvm"))
MANIFEST = json.loads(Path(__file__).with_name("author_kvm_source_manifest.json").read_text())
for filename in ("tcp_redirection.py", "tcp_util.py"):
    if hashlib.sha256((SOURCE / filename).read_bytes()).hexdigest() != MANIFEST["files"][filename]:
        raise RuntimeError(f"Author source mismatch: {filename}")
sys.modules.setdefault("libvirt", types.ModuleType("libvirt"))
sys.path.insert(0, str(SOURCE))
spec = importlib.util.spec_from_file_location("exp2_author_original", SOURCE / "tcp_redirection.py")
original = importlib.util.module_from_spec(spec)
spec.loader.exec_module(original)


class AuthorKvmBaseline(original.TcpMigrationDp):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        cfg = yaml.safe_load(Path(os.environ["RCD_CONFIG"]).read_text())
        self.react_enabled = cfg.get("react", True)
        self.clone_cfg, self.asset = cfg["clone"], cfg["protected"][0]["asset"]
        self.requests, self.key, self.acked, self.split_seen = 0, None, None, set()
        self.rec = Recorder(Path(cfg.get("metrics_dir", "/data/metrics")), .2)
        hub.spawn(self.rec.run)
        self.rec.event("baseline_source", commit=MANIFEST["commit"], directory=MANIFEST["directory"])

    @set_ev_cls(ofp_event.EventOFPPacketIn, MAIN_DISPATCHER)
    def packet_in_handler(self, ev):
        self.rec.packet_in += 1
        pkt = packet.Packet(ev.msg.data)
        ip, t = pkt.get_protocol(ipv4.ipv4), pkt.get_protocol(tcp.tcp)
        if ip and t and ip.dst == "10.0.0.1" and t.bits == tcp.TCP_PSH | tcp.TCP_ACK:
            self.requests += 1
        query = pkt.get_protocol(arp.arp)
        if query and ev.msg.match["in_port"] == 2 and query.opcode == arp.ARP_REQUEST and query.dst_ip != query.src_ip:
            self.rec.event("honey_arp_request_to_client", self.key, target=query.dst_ip)
            return self.send_packet_out(ev.msg.datapath, out_port=3, pkt=ev.msg.data)
        side = {2: "honey", 3: "client"}.get(ev.msg.match["in_port"])
        if self.acked is not None and side and ip and t:
            if t.bits == tcp.TCP_ACK:
                self.acked[side] = True
            elif t.bits == tcp.TCP_PSH | tcp.TCP_ACK:
                if not self.acked[side]:
                    self.pure_ack_first(ev, pkt, ip, t, side)
                self.acked = {"honey": False, "client": False}
        return super().packet_in_handler(ev)

    def pure_ack_first(self, ev, pkt, ip, t, side):
        eth = pkt.get_protocol(ethernet.ethernet)
        ack = packet.Packet()
        ack.add_protocol(ethernet.ethernet(dst=eth.dst, src=eth.src, ethertype=eth.ethertype))
        ack.add_protocol(ipv4.ipv4(src=ip.src, dst=ip.dst, proto=ip.proto, ttl=ip.ttl))
        ack.add_protocol(tcp.tcp(src_port=t.src_port, dst_port=t.dst_port, seq=t.seq, ack=t.ack,
                                 bits=tcp.TCP_ACK, window_size=t.window_size))
        ack.serialize()
        if side not in self.split_seen:
            self.split_seen.add(side)
            self.rec.event("pure_ack_inserted_first", self.key, side=side, c2s_pkts=self.requests)
        msg = types.SimpleNamespace(data=bytes(ack.data), datapath=ev.msg.datapath, match=ev.msg.match,
                                    msg_len=len(ack.data), total_len=len(ack.data))
        super().packet_in_handler(types.SimpleNamespace(msg=msg))

    @set_ev_cls(snortlib.EventAlert, MAIN_DISPATCHER)
    def alert_handler(self, ev):
        pkt = packet.Packet(array.array("B", ev.msg.pkt))
        ip, t = pkt.get_protocol(ipv4.ipv4), pkt.get_protocol(tcp.tcp)
        if not (ip and t):
            return
        self.key = (ip.src, t.src_port, ip.dst, t.dst_port)
        msg = ev.msg.alertmsg[0].decode(errors="replace").strip("\x00 ")
        data = pkt.protocols[-1]
        request_id = re.search(rb"sent=(\d+) Hello, server1 test", bytes(data)) if isinstance(data, (bytes, bytearray)) else None
        self.rec.event("alert", self.key, msg=msg, c2s_pkts=self.requests, alert_seq=t.seq, alert_ack=t.ack,
                       alert_request_id=int(request_id[1]) if request_id else None)
        if self.react_enabled:
            return super().alert_handler(ev)

    def create_machine(self, name, image, mac):
        self.rec.event("clone_requested", self.key, pillar="C")
        body = json.dumps({"asset": self.asset, "honeydata": False, "pillar": "C"}).encode()
        req = urllib.request.Request(self.clone_cfg["manager_url"] + "/clone", data=body,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=self.clone_cfg.get("timeout_s", 200)) as r:
                info = json.loads(r.read())
            if int(info["port"]) != 2:
                raise RuntimeError(f"clone is on port {info['port']}, authors' honey port is 2")
        except Exception as e:  # no honeypot: abort the authors' handler, the flow stays on the victim
            self.rec.event("clone_failed", self.key, error=repr(e))
            raise
        finally:
            self.sync_event.set()
        self.rec.event("clone_ready", self.key, clone=info)

    def esperar(self):
        self.sync_event.set()

    def tcp_migrate_start(self, datapath, src, dst, isn):
        self.rec.event("handover_start", self.key, port=2, reason="clone", c2s_pkts=self.requests)
        return super().tcp_migrate_start(datapath=datapath, src=src, dst=dst, isn=isn)

    def tcp_migrate_handle_synack(self, datapath, tcp_conn, tcp_conn_migrated):
        result = super().tcp_migrate_handle_synack(datapath, tcp_conn, tcp_conn_migrated)
        self.rec.event("handover_done", self.key, port=2)
        self.acked = {"honey": False, "client": False}  # the replayed request is now on its way to the honeypot
        return result
