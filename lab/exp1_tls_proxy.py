#!/usr/bin/env python3
"""Trial: stable TCP relay outside the victim; CRIU moves only the private backend.

The relay preserves the attacker's kernel TCP state without decrypting TLS/SSH. Backend
processes, keys and private TCP sockets move to the honey namespace. Unlike the paper,
the public flow continues through a permanent frontend and a second, private switch.
"""
import argparse
import ctypes
import json
import math
import os
import signal
import socket
import subprocess
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(__file__))
import exp1_tls
from exp1 import OFFLOADS, add_ids_port, no_offload, wait_connected
from exp1_tls import RATE, migrate, prepare_keys, serve_agent, shape_return_link, start_services, stop_services, workload
from mininet.link import Link, TCIntf
from mininet.log import setLogLevel
from mininet.net import Mininet
from mininet.node import OVSBridge, OVSSwitch, RemoteController

PORT = {"ssh": 4433, "h2": 8443, "mqtt": 1883}


def private_path(port):
    # Atomic bundle replacement: exactly one private backend receives frontend packets.
    flows = f"in_port=3,actions=output:{port}\nin_port={port},actions=output:3\n"
    subprocess.run(["ovs-ofctl", "-O", "OpenFlow13", "--bundle", "replace-flows", "s2", "-"],
                   input=flows, text=True, check=True)


def private_paths(attack_port, legit_port):
    """Trial A: one atomic bundle, private destination IP selects the attacker or legitimate backend port."""
    flows = (f"in_port=3,ip,nw_dst=172.16.0.1,actions=output:{attack_port}\n"
             f"in_port=3,ip,nw_dst=172.16.0.2,actions=output:{legit_port}\n"
             f"in_port={attack_port},actions=output:3\nin_port={legit_port},actions=output:3\n")
    subprocess.run(["ovs-ofctl", "-O", "OpenFlow13", "--bundle", "replace-flows", "s2", "-"],
                   input=flows, text=True, check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--proto", choices=sorted(PORT), required=True)
    ap.add_argument("--seconds", type=int, default=60)
    ap.add_argument("--delay", default="150ms")
    ap.add_argument("--out", required=True)
    ap.add_argument("--pin-cpu", type=int, help="trial: pin Mininet application process trees to one CPU")
    ap.add_argument("--single-segment", action="store_true", help="trial: limit frontend TCP GSO to one segment before fq")
    ap.add_argument("--packet-return", action="store_true", help="trial: one-frame TBF above receiver-side netem")
    ap.add_argument("--packet-diagnostics", action="store_true", help="trial: capture frontend egress and verify link/offload/qdisc state")
    ap.add_argument("--mqtt-nodelay", action="store_true", help="trial: disable Nagle only at MQTT publisher")
    ap.add_argument("--mqtt-single-loop", action="store_true", help="trial: MQTT network and publish in one thread")
    ap.add_argument("--mqtt-timing", action="store_true", help="trial: collect buffered publisher/socket timing")
    ap.add_argument("--mqtt-poll-after", action="store_true", help="trial: move network polling after publisher deadline")
    ap.add_argument("--mqtt-low-slack", action="store_true", help="trial: set publisher timer slack to 1 ns")
    ap.add_argument("--return-headroom", type=float, default=0., help="trial: return TBF capacity margin, fraction above source rate")
    ap.add_argument("--h2-fq-mbps", type=float, default=52., help="trial: H2 frontend fq rate; workload calibration only")
    ap.add_argument("--stealth-monitor", type=float, help="trial P6b: online KS-placebo monitor on frontend egress, alarm when r > this")
    ap.add_argument("--monitor-action", choices=["log", "rollback"], default="log", help="trial P6b: on alarm move the backend back to the victim")
    ap.add_argument("--monitor-jitter-us", type=float, default=0., help="trial P6b positive control: U(0,J) us added to monitored post-handover timestamps")
    ap.add_argument("--inject-jitter-us", type=float, default=0., help="trial P6b positive control: netem J us +- J us on the honey link after handover")
    cc = ap.add_mutually_exclusive_group()
    cc.add_argument("--bbr", action="store_true", help="trial: BBR congestion control on all endpoint namespaces")
    cc.add_argument("--bbr-public-only", action="store_true", help="trial: BBR only on fixed frontend and attacker; restored backend CC unchanged")
    shaping = ap.add_mutually_exclusive_group()
    shaping.add_argument("--serial-rate", action="store_true", help="trial: netem packet-size-based return-link rate")
    shaping.add_argument("--fq-source-only", action="store_true", help="trial: pace frontend flow without a second return TBF")
    shaping.add_argument("--cake-source-only", action="store_true", help="trial: CAKE deficit shaper/GSO splitting at frontend")
    args = ap.parse_args()
    if (args.single_segment or args.packet_return) and not (args.proto == "h2" and args.fq_source_only):
        ap.error("packet trials require H2 and --fq-source-only")
    if args.mqtt_nodelay and args.proto != "mqtt":
        ap.error("--mqtt-nodelay requires MQTT")
    if (args.mqtt_single_loop or args.mqtt_timing or args.mqtt_poll_after or args.mqtt_low_slack) and args.proto != "mqtt":
        ap.error("MQTT timing/single-loop requires MQTT")
    if args.mqtt_poll_after and not args.mqtt_single_loop:
        ap.error("--mqtt-poll-after requires --mqtt-single-loop")
    if args.return_headroom < 0 or (args.return_headroom and not args.packet_return):
        ap.error("nonnegative --return-headroom requires --packet-return")
    if not math.isfinite(args.h2_fq_mbps) or args.h2_fq_mbps <= 0:
        ap.error("--h2-fq-mbps must be positive and finite")
    if args.h2_fq_mbps != 52. and not (args.proto == "h2" and args.fq_source_only):
        ap.error("nondefault --h2-fq-mbps requires H2 and --fq-source-only")
    os.environ["RCD_MQTT_NODELAY"] = str(int(args.mqtt_nodelay))
    os.environ["RCD_MQTT_SINGLE_LOOP"] = str(int(args.mqtt_single_loop))
    os.environ["RCD_MQTT_TIMING"] = str(int(args.mqtt_timing))
    os.environ["RCD_MQTT_POLL_AFTER"] = str(int(args.mqtt_poll_after))
    os.environ["RCD_MQTT_LOW_SLACK"] = str(int(args.mqtt_low_slack))
    os.environ["RCD_SERIAL_RATE"] = str(int(args.serial_rate))
    if args.serial_rate:
        os.environ["RCD_DUPLEX_RATE"] = "1"
    if args.fq_source_only:
        os.environ.update(RCD_DUPLEX_RATE="0", RCD_FRONT_FQ="1")
    if args.cake_source_only:
        os.environ.update(RCD_DUPLEX_RATE="0", RCD_FRONT_FQ="0")
    a_mode = os.environ.get("RCD_A_MODE", "")
    if a_mode not in ("", "a", "noa"):
        ap.error("RCD_A_MODE must be empty, a or noa")
    if a_mode and args.stealth_monitor is not None:
        ap.error("RCD_A_MODE does not support the single-tree stealth monitor rollback")
    os.makedirs(args.out, exist_ok=True)
    ctypes.CDLL("libc.so.6", use_errno=True).prctl(36, 1)
    setLogLevel("warning")
    prepare_keys()
    subprocess.run("mn -c >/dev/null 2>&1", shell=True)
    net = Mininet(controller=None, switch=OVSSwitch, build=False, autoSetMacs=False, cleanup=True)
    net.addController("c0", controller=RemoteController, ip=socket.gethostbyname("controller"), port=6653)
    s1 = net.addSwitch("s1", protocols="OpenFlow13", failMode="secure", dpid="0000000000000001")
    s2 = net.addSwitch("s2", cls=OVSBridge, protocols="OpenFlow13", dpid="0000000000000002")
    front = net.addHost("front", ip="10.0.0.1/24", mac="00:00:00:00:00:01")
    victim = net.addHost("h1", ip="172.16.0.1/24", mac="02:00:00:00:00:01")
    honey = net.addHost("h2", ip="172.16.0.1/24", mac="02:00:00:00:00:01")
    attacker = net.addHost("a1", ip="10.0.0.3/24", mac="00:00:00:00:00:03")
    legit = vlegit = hlegit = None
    if a_mode:  # trial A: legitimate source IP owns a separate service tree and private backend IP
        legit = net.addHost("l1", ip="10.0.0.5/24", mac="00:00:00:00:00:05")
        vlegit = net.addHost("vlegit", ip="172.16.0.2/24", mac="02:00:00:00:00:02")
        hlegit = net.addHost("hlegit", ip="172.16.0.2/24", mac="02:00:00:00:00:02")
    extra = [host for host in (legit, vlegit, hlegit) if host]
    net.addLink(front, s1, port2=1)
    net.addLink(attacker, s1, port2=3, cls=Link, cls2=TCIntf, params2={"delay": args.delay, "bw": None})
    net.addLink(victim, s2, port2=1)
    net.addLink(honey, s2, port2=2)
    net.addLink(front, s2, port2=3, intfName1="front-private", addr1="02:00:00:00:00:03",
                params1={"ip": "172.16.0.3/24"})
    if a_mode:
        net.addLink(legit, s1, port2=5, cls=Link, cls2=TCIntf, params2={"delay": args.delay, "bw": None})
        net.addLink(vlegit, s2, port2=5)
        net.addLink(hlegit, s2, port2=6)
    net.build()
    root = agent = relay = legit_root = None
    base_svc = exp1_tls.SVC
    try:
        net.start()
        add_ids_port()
        congestion = {}
        for host in (front, victim, honey, attacker, *extra):
            before = host.cmd("sysctl -n net.ipv4.tcp_congestion_control").strip()
            use_bbr = args.bbr or (args.bbr_public_only and host in (front, attacker))
            if use_bbr:
                output, error, code = host.pexec(["sysctl", "-w", "net.ipv4.tcp_congestion_control=bbr"])
                if code:
                    raise RuntimeError(f"BBR failed for {host.name}: {output} {error}")
            after = host.cmd("sysctl -n net.ipv4.tcp_congestion_control").strip()
            if use_bbr and after != "bbr":
                raise RuntimeError(f"BBR not active for {host.name}: {after}")
            congestion[host.name] = {"before": before, "after": after}
        with open(f"{args.out}/congestion_control.json", "w") as fh:
            json.dump(congestion, fh, indent=2)
        if args.pin_cpu is not None:
            for host in (front, victim, honey, attacker, *extra):
                os.sched_setaffinity(host.pid, {args.pin_cpu})
        for host in (front, victim, honey, attacker, *extra):
            for intf in host.intfNames():
                no_offload(host, intf)
        for sw, ports in (("s1", (1, 3, 5) if a_mode else (1, 3)), ("s2", (1, 2, 3, 5, 6) if a_mode else (1, 2, 3))):
            for port in ports:
                subprocess.run(f"ethtool -K {sw}-eth{port} {OFFLOADS} >/dev/null 2>&1", shell=True)
        front.cmd("ip addr replace 172.16.0.3/24 dev front-private; "
                  "ip neigh replace 172.16.0.1 lladdr 02:00:00:00:00:01 nud permanent dev front-private")
        if a_mode:
            front.cmd("ip neigh replace 172.16.0.2 lladdr 02:00:00:00:00:02 nud permanent dev front-private")
        for host in (victim, honey, *extra[1:]):
            host.cmd(f"ip neigh replace 172.16.0.3 lladdr 02:00:00:00:00:03 nud permanent dev {host.name}-eth0")
        if a_mode:
            private_paths(1, 5)
        else:
            private_path(1)
        attacker.cmd(f"tc qdisc replace dev a1-eth0 root tbf rate {RATE[args.proto]} burst 64kb latency 400ms")
        shape_return_link(args.proto, args.delay)
        if a_mode:  # same shaping as the attacker link
            legit.cmd(f"tc qdisc replace dev l1-eth0 root tbf rate {RATE[args.proto]} burst 64kb latency 400ms")
            if os.environ.get("RCD_DUPLEX_RATE") == "1":
                subprocess.run(f"tc qdisc replace dev s1-eth5 root handle 1: tbf rate {RATE[args.proto]} burst 64kb latency 400ms && "
                               f"tc qdisc add dev s1-eth5 parent 1:1 handle 10: netem delay {args.delay}", shell=True, check=True)
        if args.packet_return:
            # TBF asks its child for packets whose netem delay has expired, then
            # gates their departure with a bucket holding about one full frame.
            # 1540 avoids tc's integer rate/time rounding below a 1514-byte frame.
            subprocess.run(["tc", "qdisc", "replace", "dev", "s1-eth3", "root", "handle", "1:",
                            "tbf", "rate", f"{args.h2_fq_mbps*(1+args.return_headroom):g}mbit", "burst", "1540", "limit", "2600000"], check=True)
            subprocess.run(["tc", "qdisc", "add", "dev", "s1-eth3", "parent", "1:1", "handle", "10:",
                            "netem", "delay", args.delay, "limit", "1000"], check=True)
        if args.single_segment:
            _, error, code = front.pexec(["ip", "link", "set", "dev", "front-eth0", "gso_max_segs", "1"])
            if code:
                raise RuntimeError(f"frontend GSO limit failed: {error}")
        if args.serial_rate or args.fq_source_only or args.cake_source_only:
            with open(f"{args.out}/return_qdisc.txt", "w") as fh:
                fh.write(subprocess.check_output(["tc", "-s", "qdisc", "show", "dev", "s1-eth3"], text=True))
        if args.cake_source_only:
            _, error, code = front.pexec(["tc", "qdisc", "replace", "dev", "front-eth0", "root", "cake",
                                         "bandwidth", RATE[args.proto], "besteffort", "flowblind", "raw",
                                         "rtt", "150ms", "split-gso", "no-ack-filter"])
            if code:
                raise RuntimeError(f"frontend CAKE failed: {error}")
            with open(f"{args.out}/source_qdisc.txt", "w") as fh:
                fh.write(front.cmd("tc -s qdisc show dev front-eth0"))
            with open(f"{args.out}/offload_features.txt", "w") as fh:
                for intf in front.intfNames():
                    fh.write(intf + "\n" + front.cmd(f"ethtool -k {intf}"))
        if os.environ.get("RCD_FRONT_FQ") == "1":
            _, error, code = front.pexec(["tc", "qdisc", "replace", "dev", "front-eth0", "root",
                                         "fq", "maxrate", f"{args.h2_fq_mbps:g}mbit" if args.proto == "h2" else RATE[args.proto]])
            if code:
                raise RuntimeError(f"frontend fq pacing failed: {error}")
            with open(f"{args.out}/fq_qdisc.txt", "w") as fh:
                fh.write(front.cmd("tc -s qdisc show dev front-eth0"))
            with open(f"{args.out}/fq_qdisc.json", "w") as fh:
                fh.write(front.cmd("tc -j qdisc show dev front-eth0"))
        if args.packet_diagnostics:
            link = json.loads(front.cmd("ip -d -j link show dev front-eth0"))
            if args.single_segment and link[0]["gso_max_segs"] != 1:
                raise RuntimeError(f"frontend GSO limit not applied: {link}")
            with open(f"{args.out}/packet_config.json", "w") as fh:
                json.dump({"frontend_link": link, "return_qdisc": json.loads(subprocess.check_output(
                    ["tc", "-j", "qdisc", "show", "dev", "s1-eth3"], text=True))}, fh, indent=2)
            with open(f"{args.out}/offload_features.txt", "w") as fh:
                for host in (front, attacker):
                    intf = f"{host.name}-eth0"
                    fh.write(intf + "\n" + host.cmd(f"ethtool -k {intf}"))
        if not wait_connected():
            sys.exit("switch did not connect to controller")
        if a_mode:
            exp1_tls.PER_TREE_MQTT = True
            exp1_tls.SVC = f"{base_svc}-a-legit"
            legit_root = start_services(vlegit, args.proto, service_ip="172.16.0.2")
            exp1_tls.SVC = f"{base_svc}-a-attacker"
        root = start_services(victim, args.proto, service_ip="172.16.0.1")
        if a_mode:
            with open(f"{args.out}/service_trees_before.json", "w") as fh:
                json.dump({"attacker": exp1_tls.tree(root), "legit": exp1_tls.tree(legit_root)}, fh)
            relay = front.popen(["python3", "/work/experiments/exp1_spe/a_isolation_relay.py", "--out", f"{args.out}/relay.jsonl",
                                 "--port", str(PORT[args.proto])],
                                stdout=open(f"{args.out}/relay.log", "w"), stderr=subprocess.STDOUT, start_new_session=True)
        else:
            relay = front.popen(["socat", f"TCP4-LISTEN:{PORT[args.proto]},bind=10.0.0.1,reuseaddr,fork,nodelay",
                                 f"TCP4:172.16.0.1:{PORT[args.proto]},nodelay"],
                                stdout=open(f"{args.out}/relay.log", "w"), stderr=subprocess.STDOUT,
                                start_new_session=True)

        handover = {}

        def move_backend():
            started = time.monotonic()
            handover["alert"] = time.time_ns()
            info = migrate(victim, honey, root, args.out)
            legit_info = None
            if info["ok"] and a_mode == "noa":  # ablation: whole service moves, legitimate tree too
                os.makedirs(f"{args.out}/transfer_legit", exist_ok=True)
                legit_info = migrate(vlegit, hlegit, legit_root, f"{args.out}/transfer_legit")
            info["attacker_ok"] = info["ok"]
            info["ok"] = info["ok"] and (legit_info is None or legit_info["ok"])
            if a_mode:
                info.update(a_mode=a_mode, legit_transfer=legit_info)
            if info["ok"]:
                if a_mode:
                    private_paths(2, 6 if a_mode == "noa" else 5)
                else:
                    private_path(2)
                if args.inject_jitter_us:
                    honey.cmd(f"tc qdisc replace dev h2-eth0 root netem delay {args.inject_jitter_us:g}us {args.inject_jitter_us:g}us")
                handover["done"] = time.time_ns()
            return {**info, "backend_port": 2 if info["ok"] else 1, "stable_frontend": True,
                    "wall_s": round(time.monotonic() - started, 3)}

        def watch(stream, horizon=20 * 10**9):
            """P6b: one decision 20 s after the handover (control runs: after the 100th client data packet,
            the IDS rule's trigger, + 0.25 s) with the offline statistic; rollback = CRIU back to the victim."""
            from rcd.netexp.stealth_monitor import ratio
            while len(stream.main_flow()[1]) < 100 and "done" not in handover:
                time.sleep(0.05)
            deadline = time.time() + 3
            while "done" not in handover and time.time() < deadline:
                time.sleep(0.05)
            if "done" in handover:
                kind, alert, done = "handover", handover["alert"], handover["done"]
            else:
                kind, alert = "placebo", stream.main_flow()[1][99]
                done = alert + 250_000_000
            while time.time_ns() < done + horizon:
                time.sleep(0.1)
            res = ratio(stream.main_flow()[0], alert, done, horizon, jitter=args.monitor_jitter_us * 1000,
                        seed=int(args.monitor_jitter_us * 1000))
            out = {"event": kind, "alert_ns": alert, "done_ns": done, "threshold": args.stealth_monitor,
                   "jitter_us": args.monitor_jitter_us, "inject_jitter_us": args.inject_jitter_us, **res,
                   "alarm": res["r"] is not None and res["r"] > args.stealth_monitor,
                   "decision_after_done_s": round((time.time_ns() - done) / 1e9, 3)}
            if out["alarm"] and args.monitor_action == "rollback" and kind == "handover":
                for log in ("criu_dump.log", "criu_restore.log"):
                    if os.path.exists(f"{args.out}/{log}"):
                        os.replace(f"{args.out}/{log}", f"{args.out}/forward_{log}")
                started = time.monotonic()
                info = migrate(honey, victim, root, args.out)
                if info["ok"]:
                    private_path(1)
                out["rollback"] = {**info, "wall_s": round(time.monotonic() - started, 3), "t_ns": time.time_ns()}
            with open(f"{args.out}/monitor.json", "w") as fh:
                json.dump(out, fh, indent=1)

        agent = serve_agent(move_backend, args.out)
        monitor = monitor_cap = None
        if args.stealth_monitor is not None:
            sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            from rcd.netexp.stealth_monitor import PcapStream
            monitor_cap = front.popen(["tcpdump", "-i", "front-eth0", "-s", "96", "-U", "-w", "-",
                                       f"tcp port {PORT[args.proto]}"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            stream = PcapStream(monitor_cap.stdout, PORT[args.proto])
            stream.start()
            monitor = threading.Thread(target=watch, args=(stream,), daemon=True)
            monitor.start()
        time.sleep(3)
        capture_log = f"{args.out}/attacker_capture.log" if args.packet_diagnostics else "/dev/null"
        attacker.cmd(f"tcpdump -i a1-eth0 -s 96 -U -w {args.out}/a1.pcap 'host 10.0.0.1 and tcp' >{capture_log} 2>&1 &")
        if args.packet_diagnostics:
            front.cmd(f"tcpdump -i front-eth0 -s 96 -U -w {args.out}/front.pcap 'tcp port {PORT[args.proto]}' >{args.out}/front_capture.log 2>&1 &")
        for host in (victim, honey, *extra[1:]):
            host.cmd(f"tcpdump -i {host.name}-eth0 -s 96 -U -w {args.out}/{host.name}.pcap 'tcp port {PORT[args.proto]}' >/dev/null 2>&1 &")
        if a_mode:
            legit.cmd(f"tcpdump -i l1-eth0 -s 96 -U -w {args.out}/l1.pcap 'host 10.0.0.1 and tcp' >/dev/null 2>&1 &")
        time.sleep(1)
        t0 = time.time()
        client = workload(attacker, args.proto, args.out, args.seconds)
        client.wait()
        if monitor:
            monitor.join(timeout=60)
            monitor_cap.terminate()
        if args.serial_rate or args.fq_source_only or args.cake_source_only:
            with open(f"{args.out}/qdisc_after.txt", "w") as fh:
                fh.write("return link\n" + subprocess.check_output(["tc", "-s", "qdisc", "show", "dev", "s1-eth3"], text=True))
                fh.write("frontend\n" + front.cmd("tc -s qdisc show dev front-eth0"))
        attacker.cmd("pkill -INT tcpdump; kill $(cat /tmp/a1_stunnel.pid 2>/dev/null) 2>/dev/null")
        if args.packet_diagnostics:
            front.cmd("pkill -INT tcpdump")
        for host in (victim, honey, *extra):
            host.cmd("pkill -INT tcpdump")
        time.sleep(1)
        with open(f"{args.out}/meta.json", "w") as fh:
            json.dump({"proto": args.proto, "seconds": args.seconds, "delay": args.delay,
                       "rate": RATE[args.proto], "t_start": t0, "t_end": time.time(),
                       "h2_streams": int(os.environ.get("RCD_H2_STREAMS", "1")),
                       "duplex_rate": os.environ.get("RCD_DUPLEX_RATE") == "1",
                       "mqtt_criu_compat": os.environ.get("RCD_MQTT_CRIU_COMPAT") == "1",
                       "fq_pacing": os.environ.get("RCD_FRONT_FQ") == "1",
                       "pin_cpu": args.pin_cpu,
                       "serial_rate": args.serial_rate,
                       "fq_source_only": args.fq_source_only,
                       "cake_source_only": args.cake_source_only,
                       "bbr": args.bbr, "bbr_public_only": args.bbr_public_only,
                       "single_segment": args.single_segment, "packet_return": args.packet_return,
                       "packet_diagnostics": args.packet_diagnostics,
                       "mqtt_nodelay": args.mqtt_nodelay,
                       "mqtt_single_loop": args.mqtt_single_loop, "mqtt_timing": args.mqtt_timing,
                       "mqtt_poll_after": args.mqtt_poll_after, "mqtt_low_slack": args.mqtt_low_slack,
                       "return_headroom": args.return_headroom,
                       "h2_fq_mbps": args.h2_fq_mbps if args.proto == "h2" and args.fq_source_only else None,
                       "client_exit": client.returncode, "method": "stable_tcp_proxy_criu",
                       "a_mode": a_mode or None,
                       "outside_paper": ["permanent TCP relay", "private switch", "CRIU backend transfer"]
                           + (["source-IP relay with per-identity service trees and private backend IPs"] if a_mode else [])
                           + (["frontend gso_max_segs=1"] if args.single_segment else [])
                           + ([f"receiver TBF {args.h2_fq_mbps*(1+args.return_headroom):g}mbit burst1540 before delayed child dequeue"] if args.packet_return else [])
                           + ([f"H2 frontend fq workload calibration {args.h2_fq_mbps:g}mbit"] if args.h2_fq_mbps != 52. else [])
                           + (["MQTT publisher TCP_NODELAY"] if args.mqtt_nodelay else [])
                           + (["MQTT same-thread network loop"] if args.mqtt_single_loop else [])
                           + (["buffered publish/socket timing"] if args.mqtt_timing else [])
                           + (["network poll after publish"] if args.mqtt_poll_after else [])
                           + (["publisher timer slack 1ns"] if args.mqtt_low_slack else [])
                           + ([f"return shaper headroom {args.return_headroom:.0%}"] if args.return_headroom else [])}, fh, indent=2)
    finally:
        if relay:
            try:
                os.killpg(relay.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
        if root:
            stop_services(root, args.out, args.proto)
        if legit_root:
            exp1_tls.SVC = f"{base_svc}-a-legit"
            os.makedirs(f"{args.out}/legit_tree", exist_ok=True)
            stop_services(legit_root, f"{args.out}/legit_tree", args.proto)
        exp1_tls.SVC = base_svc
        if agent:
            agent.shutdown()
        net.stop()
        subprocess.run("ip link del ids0 2>/dev/null", shell=True)


if __name__ == "__main__":
    main()
