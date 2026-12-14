"""Ryu IRS for the reactive cyber deception rebuild (paper §3, Algorithm 1).

Mode `reactive` (faithful to the authors' code): only a table-miss rule is installed, every
packet reaches the controller, which forwards it with packet-out, mirrors protected-service TCP
to the IDS port and, after a handover, translates the server side of the flow (see tcpstate.py).

Run:  ryu-manager --config-file /etc/rcd/ryu.conf rcd_controller.app
Configuration: YAML at $RCD_CONFIG (default /etc/rcd/controller.yaml).
"""
from __future__ import annotations

import array
import csv
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import yaml
from ryu.base import app_manager
from ryu.controller import ofp_event
from ryu.controller.handler import CONFIG_DISPATCHER, MAIN_DISPATCHER, set_ev_cls
from ryu.lib import hub, snortlib
from ryu.lib.packet import arp, ether_types, ethernet, ipv4, packet, tcp
from ryu.ofproto import ofproto_v1_3

from . import tcpstate
from .analyzer import Analyzer
from .tcpstate import ACK, ESTABLISHED, HANDOVER, PSH, RST, SYN, Endpoint, Flow, Handover, PreHandshake, Seg, Translator, add

IDENTITY = Translator()


def seg_from_ryu(t: tcp.tcp, payload: bytes) -> Seg:
    s = Seg(seq=t.seq, ack=t.ack, flags=t.bits, window=t.window_size, payload=payload)
    for o in t.option or []:
        if isinstance(o, tcp.TCPOptionTimestamps):
            s.tsval, s.tsecr = o.ts_val, o.ts_ecr
        elif isinstance(o, tcp.TCPOptionMaximumSegmentSize):
            s.mss = o.max_seg_size
        elif isinstance(o, tcp.TCPOptionWindowScale):
            s.wscale = o.shift_cnt
        elif isinstance(o, tcp.TCPOptionSACKPermitted):
            s.sack_perm = True
        elif isinstance(o, tcp.TCPOptionSACK):
            s.sack = [tuple(b) for b in o.blocks]
    return s


def ryu_options(s: Seg) -> list:
    nop = tcp.TCPOptionNoOperation
    opts = []
    if s.flags & SYN:
        if s.mss:
            opts.append(tcp.TCPOptionMaximumSegmentSize(max_seg_size=s.mss))
        if s.sack_perm:
            opts.append(tcp.TCPOptionSACKPermitted())
        if s.tsval is not None:
            opts.append(tcp.TCPOptionTimestamps(ts_val=s.tsval, ts_ecr=s.tsecr or 0))
        if s.wscale is not None:
            opts += [nop(), tcp.TCPOptionWindowScale(shift_cnt=s.wscale)]
        return opts
    if s.tsval is not None:
        opts += [nop(), nop(), tcp.TCPOptionTimestamps(ts_val=s.tsval, ts_ecr=s.tsecr or 0)]
    if s.sack:
        opts += [nop(), nop(), tcp.TCPOptionSACK(blocks=s.sack)]
    return opts


def build_frame(src: Endpoint, dst: Endpoint, s: Seg, ttl: int = 64, ip_id: int = 0) -> bytes:
    p = packet.Packet()
    p.add_protocol(ethernet.ethernet(dst=dst.mac, src=src.mac, ethertype=ether_types.ETH_TYPE_IP))
    p.add_protocol(ipv4.ipv4(src=src.ip, dst=dst.ip, proto=6, ttl=ttl, identification=ip_id, flags=2))
    p.add_protocol(tcp.tcp(src_port=src.port, dst_port=dst.port, seq=s.seq, ack=s.ack, bits=s.flags,
                           window_size=s.window, option=ryu_options(s)))
    if s.payload:
        p.add_protocol(s.payload)
    p.serialize()
    return bytes(p.data)


class Recorder:
    """CSV event log + periodic CPU/RAM sampler (process and container cgroup)."""

    def __init__(self, out_dir: Path, period: float):
        out_dir.mkdir(parents=True, exist_ok=True)
        self.events = (out_dir / "events.csv").open("a", newline="")
        self.ev = csv.writer(self.events)
        self.samples = (out_dir / "samples.csv").open("a", newline="")
        self.sw = csv.writer(self.samples)
        if self.events.tell() == 0:
            self.ev.writerow(["t", "event", "flow", "detail"])
        if self.samples.tell() == 0:
            self.sw.writerow(["t", "proc_rss_mb", "proc_cpu_pct", "cg_mem_mb", "cg_cpu_pct", "packet_in"])
        self.period, self.packet_in = period, 0
        self.lock = threading.Lock()

    def event(self, name: str, flow=None, **detail) -> None:
        with self.lock:
            self.ev.writerow([f"{time.time():.6f}", name, flow or "", json.dumps(detail)])
            self.events.flush()

    @staticmethod
    def _proc():
        with open("/proc/self/stat") as fh:
            f = fh.read().split(")")[-1].split()
        cpu = (int(f[11]) + int(f[12])) / os.sysconf("SC_CLK_TCK")
        with open("/proc/self/status") as fh:
            rss = next(int(line.split()[1]) for line in fh if line.startswith("VmRSS")) / 1024
        return cpu, rss

    @staticmethod
    def _cgroup():
        try:
            mem = int(Path("/sys/fs/cgroup/memory.current").read_text()) / 2**20
            usage = next(int(line.split()[1]) for line in Path("/sys/fs/cgroup/cpu.stat").read_text().splitlines()
                         if line.startswith("usage_usec")) / 1e6
            return usage, mem
        except (OSError, StopIteration, ValueError):
            return None, None

    def run(self) -> None:
        cpu0, _ = self._proc()
        cg0, _ = self._cgroup()
        t0 = time.time()
        while True:
            hub.sleep(self.period)
            t = time.time()
            cpu, rss = self._proc()
            cg, cgm = self._cgroup()
            dt = t - t0
            pc = 100 * (cpu - cpu0) / dt
            cgc = 100 * (cg - cg0) / dt if cg is not None and cg0 is not None else ""
            with self.lock:
                self.sw.writerow([f"{t:.3f}", f"{rss:.1f}", f"{pc:.2f}", f"{cgm:.1f}" if cgm else "",
                                  f"{cgc:.2f}" if cgc != "" else "", self.packet_in])
                self.samples.flush()
            cpu0, cg0, t0 = cpu, cg, t


class RcdController(app_manager.RyuApp):
    OFP_VERSIONS = [ofproto_v1_3.OFP_VERSION]
    _CONTEXTS = {"snortlib": snortlib.SnortLib}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        cfg = yaml.safe_load(Path(os.environ.get("RCD_CONFIG", "/etc/rcd/controller.yaml")).read_text())
        self.cfg = cfg
        self.protected = {p["ip"]: p for p in cfg["protected"]}
        self.victim_ports = {p["port"] for p in cfg["protected"]}
        self.honey_ports = set(cfg.get("honey_ports", []))
        self.ids_port = cfg["ids_port"]
        self.analyzer = Analyzer(cfg.get("cia_map", {}), cfg.get("default_pillar", "C"))
        self.rec = Recorder(Path(cfg.get("metrics_dir", "/data/metrics")), cfg.get("sample_period_s", 0.2))
        self.dp = None
        self.mac_to_port: dict = {}
        self.ip_to_mac = {ip: p["mac"] for ip, p in self.protected.items()}
        self.flows: dict = {}            # (cip, cport, sip, sport) -> Flow
        self.handovers: dict = {}        # key -> Handover in progress
        self.cuts: dict = {}             # key -> (port, reason): handover requested, waiting for quiescence
        self.buffers: dict = {}          # key -> [raw client frames] held during a handover
        self.migrating: set = set()
        self.pre: dict = {}              # key -> PreHandshake opened at alert time
        self.migrate_tried: set = set()  # flows already moved (or tried) with CRIU
        self.clone_wait: dict = {}       # key -> requests the victim may still serve while the clone boots
        self.clone_jobs: dict = {}       # key -> {port | error}: one clone per flow, shared by PREPARE and MIGRATE
        self.fast_flows: set = set()     # trial: public flow stays on a permanent TCP frontend
        # SYN to the new backend when the alert arrives (authors' code) instead of at the cut;
        # RCD_HANDSHAKE_AT_ALERT=0 selects the earlier cut-time handshake for comparison
        env = os.environ.get("RCD_HANDSHAKE_AT_ALERT", "")
        self.handshake_at_alert = env.lower() in ("1", "true", "yes") if env else cfg.get("handshake_at_alert", True)
        tcpstate.TS_WALLCLOCK = bool(cfg.get("ts_wallclock"))
        tcpstate.PRESERVE_METADATA = cfg.get("preserve_transport_metadata", True)
        self.handover_integrity = cfg.get("handover_integrity", True)
        self.snort = kwargs["snortlib"]
        self.snort.set_config({"unixsock": True})
        self.snort.start_socket_server()
        hub.spawn(self.rec.run)

    # -- OpenFlow plumbing ------------------------------------------------------------------
    @set_ev_cls(ofp_event.EventOFPSwitchFeatures, CONFIG_DISPATCHER)
    def features(self, ev):
        dp = ev.msg.datapath
        self.dp = dp
        ofp, parser = dp.ofproto, dp.ofproto_parser
        inst = [parser.OFPInstructionActions(ofp.OFPIT_APPLY_ACTIONS,
                                             [parser.OFPActionOutput(ofp.OFPP_CONTROLLER, ofp.OFPCML_NO_BUFFER)])]
        dp.send_msg(parser.OFPFlowMod(datapath=dp, priority=0, match=parser.OFPMatch(), instructions=inst))
        self.rec.event("switch_connected", detail_dpid=dp.id)

    def out(self, ports, data: bytes) -> None:
        dp = self.dp
        ofp, parser = dp.ofproto, dp.ofproto_parser
        acts = [parser.OFPActionOutput(p) for p in ports]
        dp.send_msg(parser.OFPPacketOut(datapath=dp, buffer_id=ofp.OFP_NO_BUFFER, in_port=ofp.OFPP_CONTROLLER,
                                        actions=acts, data=data))

    def l2_ports(self, dst_mac: str, in_port: int) -> list:
        if dst_mac in self.mac_to_port:
            return [self.mac_to_port[dst_mac]]
        for p in self.protected.values():
            if p["mac"] == dst_mac:
                return [p["port"]]
        return [self.dp.ofproto.OFPP_FLOOD]

    def stable_frontend_flows(self, key, f: Flow) -> None:
        """Trial: OVS forwards an established public TCP flow and mirrors it to Snort.

        Safe only for the stable frontend: public ports/sequence space never change.
        The application backend still moves on the separate private switch.
        """
        if key in self.fast_flows:
            return
        dp = self.dp
        ofp, parser = dp.ofproto, dp.ofproto_parser
        for src, dst, in_port, out_port in ((f.client, f.server, f.client_port, f.backend_port),
                                            (f.server, f.client, f.backend_port, f.client_port)):
            match = parser.OFPMatch(in_port=in_port, eth_type=0x0800, ip_proto=6,
                                    ipv4_src=src.ip, ipv4_dst=dst.ip, tcp_src=src.port, tcp_dst=dst.port)
            actions = [parser.OFPActionOutput(out_port), parser.OFPActionOutput(self.ids_port)]
            inst = [parser.OFPInstructionActions(ofp.OFPIT_APPLY_ACTIONS, actions)]
            dp.send_msg(parser.OFPFlowMod(datapath=dp, priority=100, idle_timeout=120,
                                         match=match, instructions=inst))
        self.fast_flows.add(key)
        self.rec.event("data_plane_flow_installed", key, frontend_port=f.backend_port)

    @set_ev_cls(ofp_event.EventOFPPacketIn, MAIN_DISPATCHER)
    def packet_in(self, ev):
        msg = ev.msg
        self.rec.packet_in += 1
        in_port = msg.match["in_port"]
        pkt = packet.Packet(msg.data)
        eth = pkt.get_protocol(ethernet.ethernet)
        if eth is None or eth.ethertype in (ether_types.ETH_TYPE_LLDP, ether_types.ETH_TYPE_IPV6):
            return
        backend = in_port in self.victim_ports or in_port in self.honey_ports
        if not backend and in_port != self.ids_port:
            self.mac_to_port[eth.src] = in_port
        a = pkt.get_protocol(arp.arp)
        if a:
            return self.handle_arp(a, eth, in_port, backend, msg.data)
        ip = pkt.get_protocol(ipv4.ipv4)
        if ip and not backend:
            self.ip_to_mac.setdefault(ip.src, eth.src)
        t = pkt.get_protocol(tcp.tcp)
        if ip and t and (ip.dst in self.protected or ip.src in self.protected):
            payload = pkt.protocols[-1] if isinstance(pkt.protocols[-1], (bytes, bytearray)) else b""
            return self.handle_tcp(ip, t, bytes(payload), eth, in_port, backend, msg.data)
        if in_port in self.honey_ports:
            return  # a decoy never talks outside a redirected flow
        if (ip and ip.proto == 1 and self.cfg.get("icmp_flow_cache") and in_port != self.ids_port
                and (ip.src in self.protected or ip.dst in self.protected)):
            ports = self.l2_ports(eth.dst, in_port)
            if len(ports) == 1 and ports[0] < self.dp.ofproto.OFPP_MAX:
                # Trial: learn an exact ICMP route, keeping every packet visible to IDS.
                parser = self.dp.ofproto_parser
                match = parser.OFPMatch(in_port=in_port, eth_type=0x0800, ip_proto=1,
                                        ipv4_src=ip.src, ipv4_dst=ip.dst, eth_dst=eth.dst)
                actions = [parser.OFPActionOutput(ports[0]), parser.OFPActionOutput(self.ids_port)]
                inst = [parser.OFPInstructionActions(self.dp.ofproto.OFPIT_APPLY_ACTIONS, actions)]
                self.dp.send_msg(parser.OFPFlowMod(datapath=self.dp, priority=50, idle_timeout=30,
                                                 match=match, instructions=inst))
                self.rec.event("icmp_flow_cached", source=ip.src, target=ip.dst, in_port=in_port, out_port=ports[0])
                return self.out([ports[0], self.ids_port], msg.data)
        self.out(self.l2_ports(eth.dst, in_port), msg.data)

    def handle_arp(self, a, eth, in_port, backend, data):
        if in_port in self.honey_ports and a.opcode == arp.ARP_REPLY:
            return
        if a.opcode == arp.ARP_REQUEST and a.dst_ip in self.ip_to_mac:
            mac = self.ip_to_mac[a.dst_ip]
            p = packet.Packet()
            p.add_protocol(ethernet.ethernet(dst=eth.src, src=mac, ethertype=ether_types.ETH_TYPE_ARP))
            p.add_protocol(arp.arp(opcode=arp.ARP_REPLY, src_mac=mac, src_ip=a.dst_ip, dst_mac=a.src_mac, dst_ip=a.src_ip))
            p.serialize()
            return self.out([in_port], bytes(p.data))
        if not backend:
            self.ip_to_mac.setdefault(a.src_ip, a.src_mac)
        if in_port in self.honey_ports:
            return
        ports = [p for p in self.mac_to_port.values() if p != in_port] + [p for p in self.victim_ports if p != in_port]
        self.out(sorted(set(ports)) or [self.dp.ofproto.OFPP_FLOOD], data)

    # -- TCP --------------------------------------------------------------------------------
    def handle_tcp(self, ip, t, payload, eth, in_port, backend, data):
        if not backend:  # client -> protected service
            key = (ip.src, t.src_port, ip.dst, t.dst_port)
            f = self.flows.get(key)
            s = seg_from_ryu(t, payload)
            if f is None:
                if not (t.bits & SYN) or t.bits & ACK:
                    return self.out([self.protected[ip.dst]["port"]], data)
                f = Flow(client=Endpoint(ip.src, t.src_port, eth.src), server=Endpoint(ip.dst, t.dst_port, eth.dst),
                         client_port=in_port, victim_port=self.protected[ip.dst]["port"],
                         backend_port=self.protected[ip.dst]["port"], c_syn=s)
                self.flows[key] = f
                self.rec.event("flow_new", key)
            if payload and f.state == ESTABLISHED and key in self.clone_wait:
                # Exp2 hybrid (trial 2026-11-16, outside the paper): asynchronous clone, selective
                # blocking. The victim serves `exposure_budget` requests after the alert; later
                # requests wait for the clone, ACKs still pass with ack_during_clone.
                if self.clone_wait[key] > 0:
                    self.clone_wait[key] -= 1
                else:
                    f.state = HANDOVER
                    self.rec.event("selective_block_start", key, c2s_pkts=f.c2s_data_pkts)
            if f.state == HANDOVER:
                clone_hold = (key in self.migrating and key not in self.handovers
                              and self.cfg.get("clone", {}).get("blocking"))  # the paper's wait, not module H
                if not self.handover_integrity and not clone_hold:
                    # Ablation: keep forwarding to the current backend instead of holding
                    # bytes until the new connection is ready (the source demo's approach).
                    f.on_client(s)
                    frame = data if f.xlate == IDENTITY else build_frame(f.client, f.server, f.xlate.to_backend(s), ip.ttl, ip.identification)
                    self.rec.event("handover_unbuffered_forward", key, payload_bytes=len(payload))
                    return self.out([f.backend_port, self.ids_port], frame)
                if (self.cfg.get("clone", {}).get("ack_during_clone") and key in self.migrating
                        and key not in self.handovers and t.bits in (ACK, ACK | PSH)):
                    # Trial: release only ACKs of bytes the client already received; keep
                    # application requests buffered until the cold clone is ready.
                    ack = seg_from_ryu(t, b"")
                    ack.flags = ACK
                    f.on_client(ack)
                    if payload:
                        self.buffers.setdefault(key, []).append(data)
                    self.rec.event("clone_wait_ack_forwarded", key, buffered_payload=bool(payload))
                    return self.out([f.backend_port, self.ids_port],
                                    build_frame(f.client, f.server, f.xlate.to_backend(ack), ip.ttl, ip.identification))
                self.buffers.setdefault(key, []).append(data)
                return
            f.on_client(s)
            if key in self.cuts and (f.quiescent or not self.handover_integrity):
                # this request is not delivered to the old backend: it is in f.pending and the
                # new backend receives it as the replay
                self.out([self.ids_port], data)
                return self.start_handover(key, f)
            if f.xlate == IDENTITY:
                if (self.cfg.get("stable_frontend_fastpath") and self.cfg.get("migrate", {}).get("stable_frontend")
                        and f.state == ESTABLISHED):
                    self.stable_frontend_flows(key, f)
                return self.out([f.backend_port, self.ids_port], data)
            frame = build_frame(f.client, f.server, f.xlate.to_backend(s), ip.ttl, ip.identification)
            return self.out([f.backend_port, self.ids_port], frame)

        key = (ip.dst, t.dst_port, ip.src, t.src_port)  # backend -> client
        f = self.flows.get(key)
        if f is None:
            return self.out(self.l2_ports(eth.dst, in_port), data) if in_port in self.victim_ports else None
        s = seg_from_ryu(t, payload)
        p = self.pre.get(key)
        if p is not None and in_port == p.port:
            if (t.bits & (SYN | ACK)) == (SYN | ACK) and p.synack is None:
                self.out([p.port], build_frame(f.client, f.server, p.on_synack(s)))
                self.rec.event("prehandshake_done", key, port=p.port)
            return  # the pre-established backend idles until the cut
        h = self.handovers.get(key)
        if h is not None:
            if in_port == h.port and (t.bits & (SYN | ACK)) == (SYN | ACK):
                return self.finish_handover(key, f, h, s)
            if in_port == h.port and t.bits & ACK and not t.bits & (SYN | RST):
                # challenge ACK: the target still holds an old socket for this 4-tuple; its ack
                # field is that socket's exact rcv_nxt, so reset it and let react() resend the SYN
                self.out([h.port], build_frame(f.client, f.server, Seg(seq=t.ack, ack=0, flags=RST, window=0)))
                self.rec.event("challenge_ack_reset", key, port=h.port)
            return  # during the cut nothing from either backend reaches the client
        if in_port != f.backend_port:
            return  # the cut-off backend (or a stray decoy) must not reach the client
        if t.bits & SYN and f.state != "ESTABLISHING":
            return  # a late duplicate SYN/ACK of a backend handshake is not the client's business
        f.on_backend_ack(s)
        cs = f.xlate.to_client(s)
        f.on_server(cs)
        if f.xlate == IDENTITY:
            return self.out([f.client_port, self.ids_port], data)
        frame = build_frame(f.server, f.client, cs, ip.ttl, ip.identification)
        self.out([f.client_port, self.ids_port], frame)

    def finish_handover(self, key, f: Flow, h: Handover, synack: Seg, synack_t: float | None = None):
        old_port = h.old_port
        segs, rsts = h.on_synack(synack, synack_t=synack_t)
        for s in segs:
            self.out([h.port], build_frame(f.client, f.server, s))
        for rst in rsts:
            self.out([old_port], build_frame(f.client, f.server, rst))
        del self.handovers[key]
        x = f.xlate
        self.rec.event("handover_done", key, port=h.port, redirected=f.redirected, dseq=x.dseq, dts=x.dts,
                       ws=[x.ws_backend, x.ws_client_view], replayed=sum(len(s.payload) for s in segs))
        self.replay_buffer(key, f)
        self.migrating.discard(key)

    def replay_buffer(self, key, f: Flow) -> None:
        """Client frames held during a handover go to the flow's current backend."""
        for data in self.buffers.pop(key, []):
            pkt = packet.Packet(data)
            ip, t = pkt.get_protocol(ipv4.ipv4), pkt.get_protocol(tcp.tcp)
            payload = pkt.protocols[-1] if isinstance(pkt.protocols[-1], (bytes, bytearray)) else b""
            self.handle_tcp(ip, t, bytes(payload), pkt.get_protocol(ethernet.ethernet), f.client_port, False, data)

    def migrate(self, key, f: Flow) -> None:
        """Exp1 encrypted protocols: the lab agent moves the victim's service process, TCP sockets included,
        to the honey with CRIU, so the application session goes on with its keys and sequence numbers (the
        paper gives no mechanism for this, docs/fidelity-audit.md). The controller holds the client's
        packets meanwhile, then points the flow at the honey port without translation."""
        port, m = sorted(self.honey_ports)[0], self.cfg["migrate"]
        if m.get("stable_frontend"):
            port = f.backend_port
        if key in self.migrate_tried:
            return  # one attempt per flow: the rule keeps alerting after packet 100
        self.migrate_tried.add(key)
        if not m.get("stable_frontend"):
            f.state = HANDOVER
        self.rec.event("handover_start", key, port=port, reason="criu_migrate", c2s_pkts=f.c2s_data_pkts)
        info = {"ok": False}
        try:
            req = urllib.request.Request(m["url"], data=b"{}", headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=m.get("timeout_s", 60)) as r:
                info = json.loads(r.read())
        finally:
            if info.get("ok"):
                f.backend_port, f.redirected, f.migrations = port, True, f.migrations + 1
            f.state = ESTABLISHED
            self.rec.event("handover_done" if info.get("ok") else "handover_failed", key, port=f.backend_port,
                           redirected=f.redirected, held=len(self.buffers.get(key, [])), **info)
            self.replay_buffer(key, f)

    # -- IDS alert -> IRS decision -------------------------------------------------------
    @set_ev_cls(snortlib.EventAlert, MAIN_DISPATCHER)
    def alert(self, ev):
        msg = ev.msg
        text = msg.alertmsg[0].decode(errors="replace").strip("\x00 ")
        pkt = packet.Packet(array.array("B", msg.pkt))
        ip, t = pkt.get_protocol(ipv4.ipv4), pkt.get_protocol(tcp.tcp)
        if not (ip and t):
            return
        key = (ip.src, t.src_port, ip.dst, t.dst_port)
        if key not in self.flows:
            key = (ip.dst, t.dst_port, ip.src, t.src_port)
        f = self.flows.get(key)
        pillar = self.analyzer.classify(text)
        request_id = re.search(rb"sent=(\d+) Hello, server1 test", bytes(pkt.protocols[-1])) if isinstance(pkt.protocols[-1], (bytes, bytearray)) else None
        self.rec.event("alert", key, msg=text, pillar=pillar,
                       c2s_pkts=f.c2s_data_pkts if f and key not in self.fast_flows else None,
                       alert_seq=t.seq, alert_ack=t.ack, alert_request_id=int(request_id[1]) if request_id else None)
        if f is None or key in self.migrating or f.state != ESTABLISHED:
            return
        if not self.cfg.get("react", True):  # control runs: the alert is logged, the flow stays on the victim
            return
        if text.startswith(self.cfg.get("clone", {}).get("prepare_msg") or "\0"):
            # Exp2 trial 2026-11-16 (outside the paper): an early-warning rule starts the clone;
            # the flow stays on the victim until the MIGRATE alert.
            if key not in self.clone_jobs:
                hub.spawn(self.prepare, key, f, pillar)
            return
        if f.redirected and self.cfg.get("on_repeat_alert", "revert") == "ignore":
            return
        self.migrating.add(key)
        hub.spawn(self.react, key, f, pillar)

    def react(self, key, f: Flow, pillar: str):
        try:
            if f.redirected and self.cfg.get("on_repeat_alert", "revert") == "revert":
                port, why = f.victim_port, "restore"
            elif self.cfg.get("migrate", {}).get("enabled"):
                return self.migrate(key, f)
            elif self.cfg.get("clone", {}).get("enabled"):
                c = self.cfg["clone"]
                if c.get("blocking") and "exposure_budget" in c:
                    self.clone_wait[key] = int(c["exposure_budget"])
                elif c.get("blocking"):
                    f.state = HANDOVER  # authors' KVM code: the flow waits until the clone is up
                try:
                    port, why = self.clone_port(key, f, pillar), "clone"
                finally:
                    self.clone_wait.pop(key, None)
            else:
                port, why = sorted(self.honey_ports)[0], "static_honey"
            self.honey_ports.add(port) if port != f.victim_port else None
            if self.handshake_at_alert and f.state != HANDOVER and port != f.backend_port:
                p = PreHandshake(f, port)
                self.pre[key] = p
                self.out([port], build_frame(f.client, f.server, p.syn()))
                self.rec.event("prehandshake_start", key, port=port, syn_seq=p.syn_seq)
                deadline = time.time() + 0.5
                while p.synack is None and time.time() < deadline:
                    hub.sleep(0.002)
            # Cut at the first quiescent moment: the next client packet that acknowledges every
            # server byte starts the handover from packet-in (handle_tcp); polling misses the
            # ~1 ms windows of a request/response exchange.
            self.cuts[key] = (port, why)
            if not self.handover_integrity or f.quiescent or f.state == HANDOVER:
                self.start_handover(key, f)
            deadline = time.time() + self.cfg.get("handover_wait_quiescent_s", 2.0)
            while key in self.cuts and time.time() < deadline:
                hub.sleep(0.002)
            if key in self.cuts:
                self.start_handover(key, f)
            h = self.handovers.get(key)
            if h is None:
                return
            for i, wait in enumerate((0.2, 0.5, 1.0, 1.0)):  # SYN already sent by start_handover
                t_end = time.time() + wait
                while time.time() < t_end:
                    hub.sleep(0.002)
                    if key not in self.handovers:
                        return
                if i < 3:
                    self.out([port], build_frame(f.client, f.server, h.syn))
            self.rec.event("handover_failed", key, port=port)
            del self.handovers[key]
            f.state = ESTABLISHED
            for data in self.buffers.pop(key, []):
                self.out([f.backend_port, self.ids_port], data)
        except Exception as e:  # keep the controller alive; the flow stays on its backend
            self.rec.event("react_error", key, error=repr(e))
            f.state = ESTABLISHED
        finally:
            if key not in self.handovers:
                self.migrating.discard(key)

    def start_handover(self, key, f: Flow) -> None:
        port, why = self.cuts.pop(key)
        h = Handover(f, port)
        h.syn = h.start(replay_latest=not self.handover_integrity)
        self.handovers[key] = h
        p = self.pre.pop(key, None)
        reuse = p is not None and p.usable(h)
        self.rec.event("handover_start", key, port=port, reason=why, quiescent=f.quiescent,
                       pending=len(f.pending), c2s_pkts=f.c2s_data_pkts, prehandshake=reuse)
        if reuse:
            return self.finish_handover(key, f, h, p.synack, p.synack_t)
        if p is not None and p.synack is not None:  # the client moved on: drop the stale backend socket
            self.out([p.port], build_frame(f.client, f.server, Seg(seq=add(p.syn_seq, 1), ack=0, flags=RST, window=0)))
        self.out([port], build_frame(f.client, f.server, h.syn))

    def prepare(self, key, f: Flow, pillar: str) -> None:
        try:
            self.clone_port(key, f, pillar)
        except Exception as e:
            self.rec.event("prepare_error", key, error=repr(e))

    def clone_port(self, key, f: Flow, pillar: str) -> int:
        job = self.clone_jobs.get(key)
        if job is None:
            job = self.clone_jobs[key] = {}
            try:
                job["port"] = self.request_clone(key, f, pillar)
            except Exception as e:
                job["error"] = e
        while not job:
            hub.sleep(0.002)
        if "error" in job:
            raise job["error"]
        return job["port"]

    def request_clone(self, key, f: Flow, pillar: str) -> int:
        c = self.cfg["clone"]
        # honeydata only when confidentiality or integrity is at risk (Algorithm 1, line 15)
        body = {"asset": self.protected[f.server.ip]["asset"],
                "honeydata": c.get("honeydata", True) and pillar in ("C", "I"), "pillar": pillar}
        if c.get("op_id"):  # trial 2026-10-30 (P1): every retry of this flow's clone carries one key
            body["op_id"] = "%s:%d-%s:%d" % key
        self.rec.event("clone_requested", key, pillar=pillar, op_id=body.get("op_id"))
        req = urllib.request.Request(c["manager_url"] + "/clone", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
        timeouts = c.get("retry_timeouts_s") or [c.get("timeout_s", 120)]  # default: one attempt, as before
        for i, timeout in enumerate(timeouts):
            try:
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    info = json.loads(r.read())
                break
            except urllib.error.HTTPError:
                raise
            except (OSError, urllib.error.URLError) as e:  # timeout or connection error: retry, same op_id
                self.rec.event("clone_retry", key, attempt=i + 1, timeout_s=timeout, error=repr(e))
                if i == len(timeouts) - 1:
                    raise
        self.rec.event("clone_ready", key, clone=info)
        return int(info["port"])
