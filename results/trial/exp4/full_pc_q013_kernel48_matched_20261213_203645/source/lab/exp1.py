#!/usr/bin/env python3
"""Exp1 (paper §4.2.1-4.2.2) inside the lab container: Mininet topology of Fig. 3.

    s1 port 1  h1  victim  10.0.0.1  00:00:00:00:00:01
    s1 port 2  h2  honey   10.0.0.1  00:00:00:00:00:01   (pre-existing: Exp1 skips step 3)
    s1 port 3  a1  attacker 10.0.0.3 (netem 150 ms on the switch side, as the authors' code)
    s1 port 4  ids0 mirror port (Snort container shares this network namespace)
    s1 port 6  a2  second attacker 10.0.0.4 (case "two")
    s1 port 10+ sat<k> ICMP load generators 10.0.0.(100+k) (saturated environment)

Cases: one = 1 attacker; two = 2 attackers in parallel; seq = 1 attacker, 2 attacks (100, 200).
Usage (from the host): docker exec rcd-lab python3 /work/lab/exp1.py --case one --out /work/results/official/exp1/run
"""
import argparse
import json
import os
import socket
import signal
import subprocess
import sys
import time

from mininet.link import Link, TCIntf
from mininet.log import setLogLevel
from mininet.net import Mininet
from mininet.node import OVSSwitch, RemoteController

TOOLS = "/work/rcd/netexp"
OFFLOADS = "tx off rx off tso off gso off gro off"


def no_offload(node, intf):
    node.cmd(f"ethtool -K {intf} {OFFLOADS} >/dev/null 2>&1")


def build(args, ctrl_ip):
    net = Mininet(controller=None, switch=OVSSwitch, build=False, autoSetMacs=False, cleanup=True)
    net.addController("c0", controller=RemoteController, ip=ctrl_ip, port=6653)
    s1 = net.addSwitch("s1", protocols="OpenFlow13", failMode="secure", dpid="0000000000000001")
    h1 = net.addHost("h1", ip="10.0.0.1/24", mac="00:00:00:00:00:01")
    h2 = net.addHost("h2", ip="10.0.0.1/24", mac="00:00:00:00:00:01")
    net.addLink(h1, s1, port2=1)
    net.addLink(h2, s1, port2=2)
    attackers = [net.addHost("a1", ip="10.0.0.3/24", mac="00:00:00:00:00:03")]
    net.addLink(attackers[0], s1, port2=3, cls=Link, cls2=TCIntf, params2={"delay": args.delay})
    if args.case == "two":
        attackers.append(net.addHost("a2", ip="10.0.0.4/24", mac="00:00:00:00:00:04"))
        net.addLink(attackers[1], s1, port2=6, cls=Link, cls2=TCIntf, params2={"delay": args.delay})
    sats = []
    for k in range(args.saturators):
        h = net.addHost(f"sat{k}", ip=f"10.0.0.{100 + k}/24", mac=f"00:00:00:00:01:{k:02x}")
        net.addLink(h, s1, port2=10 + k)
        sats.append(h)
    net.build()
    return net, s1, h1, h2, attackers, sats


def add_ids_port():
    subprocess.run("ip link del ids0 2>/dev/null; ip link add ids0 type veth peer name s1-eth4 && "
                   "ip link set ids0 up && ip link set s1-eth4 up && ip link set ids0 promisc on && "
                   f"ethtool -K ids0 {OFFLOADS} >/dev/null 2>&1; "
                   "ovs-vsctl add-port s1 s1-eth4 -- set interface s1-eth4 ofport_request=4", shell=True, check=True)


def wait_connected(timeout=30):
    t0 = time.time()
    while time.time() - t0 < timeout:
        r = subprocess.run("ovs-vsctl --columns=is_connected list controller", shell=True, capture_output=True, text=True)
        if "true" in r.stdout:
            return True
        time.sleep(0.5)
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", choices=["one", "two", "seq"], default="one")
    ap.add_argument("--count", type=int, default=250, help="messages per attacker (Fig. 4: 250)")
    ap.add_argument("--saturators", type=int, default=0)
    ap.add_argument("--sat-interval", type=float, default=0.01, help="ping interval per saturator (s)")
    ap.add_argument("--sat-preload", type=int, default=25, help="closed mode: echo requests kept in flight per host")
    ap.add_argument("--icmp-fastpath", action="store_true", help="trial: forward background ICMP in OVS and mirror it to IDS")
    ap.add_argument("--sat-mode", choices=["ping", "flood", "closed", "paced"], default="closed",
                    help="ping: iputils ping -i; flood: hping3 --icmp -i u<sat-interval in us> (open loop, "
                         "sat-interval 0 = --flood); closed: ping -f -l <sat-preload> (closed loop, "
                         "steady queue at the controller)")
    ap.add_argument("--sat-payload", type=int, default=0, help="ICMP payload bytes for hping3; trial uses56 to match ping; default preserves old hping size")
    ap.add_argument("--delay", default="150ms")
    ap.add_argument("--warmup", type=float, default=5.0, help="saturation warm-up before the attack traffic (s)")
    ap.add_argument("--capture-drain-s", type=float, default=0.0, help="post-workload capture drain; no change to request pacing")
    ap.add_argument("--echo-lines", action="store_true", help="supplementary line-framed ID echo probe")
    ap.add_argument("--capture-snaplen", type=int, default=128, help="attacker capture length; 0 captures complete packets")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    if args.saturators > 40:
        sys.exit("at most 40 saturators: Mininet sends all ports in one ovs-vsctl line (PTY limit 4095 chars)")
    os.makedirs(args.out, exist_ok=True)
    setLogLevel("warning")
    ctrl_ip = socket.gethostbyname("controller")
    subprocess.run("mn -c >/dev/null 2>&1", shell=True)
    net, s1, h1, h2, attackers, sats = build(args, ctrl_ip)
    paced = []

    def stop_paced():
        for proc, log in paced:
            if proc.poll() is None:
                proc.send_signal(signal.SIGINT)
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                log.write("Paced sender required forced stop; output must be inspected.\n")
            log.close()
        paced.clear()

    try:
        net.start()
        add_ids_port()
        for node in [h1, h2, *attackers, *sats]:
            for intf in node.intfNames():
                no_offload(node, intf)
                peer = node.intf(intf).link.intf2 if node.intf(intf).link.intf1.node is node else node.intf(intf).link.intf1
                no_offload(s1, peer.name)
        if not wait_connected():
            sys.exit("switch did not connect to the controller")
        if args.icmp_fastpath:
            for k, host in enumerate(sats):
                for match, port in ((f"in_port={10+k},ip,nw_proto=1,nw_dst=10.0.0.1", 1),
                                    (f"in_port=1,ip,nw_proto=1,nw_src=10.0.0.1,nw_dst={host.IP()}", 10+k)):
                    subprocess.run(["ovs-ofctl", "-O", "OpenFlow13", "add-flow", "s1",
                                    f"priority=50,{match},actions=output:{port},output:4"], check=True)
        echo_flag = " --echo-lines" if args.echo_lines else ""
        h1.cmd(f"python3 {TOOLS}/echo_server.py --bind 10.0.0.1 --log {args.out}/victim.csv{echo_flag} &")
        h2.cmd(f"python3 {TOOLS}/echo_server.py --bind 10.0.0.1 --log {args.out}/honey.csv{echo_flag} &")
        time.sleep(3)  # servers listening, Snort attached to ids0
        for h in sats:
            if args.sat_mode == "paced":
                log = open(f"{args.out}/{h.name}_paced.log", "w")
                proc = h.popen(["python3", f"{TOOLS}/icmp_paced.py", "--target", "10.0.0.1",
                    "--interval", str(args.sat_interval), "--payload", str(args.sat_payload),
                    "--out", f"{args.out}/{h.name}_paced.json"], stdout=log, stderr=subprocess.STDOUT)
                paced.append((proc, log))
            elif args.sat_mode == "closed":
                h.cmd(f"ping -q -f -l {args.sat_preload} 10.0.0.1 > {args.out}/{h.name}_ping.txt 2>&1 &")
            elif args.sat_mode == "flood":
                rate = f"-i u{int(args.sat_interval * 1e6)}" if args.sat_interval > 0 else "--flood"
                h.cmd(f"hping3 --icmp {rate} -d {args.sat_payload} -q 10.0.0.1 > {args.out}/{h.name}_ping.txt 2>&1 &")
            else:
                h.cmd(f"ping -q -i {args.sat_interval} 10.0.0.1 > {args.out}/{h.name}_ping.txt 2>&1 &")
        if sats:
            time.sleep(args.warmup)
        for a in attackers:  # attacker-side capture for the stealth checks (IP/MAC, size, TTL, loss, RST)
            a.cmd(f"tcpdump -i {a.name}-eth0 -s {args.capture_snaplen} -U -w {args.out}/{a.name}.pcap tcp port 11111 >/dev/null 2>&1 &")
        time.sleep(1)
        start_at = time.time() + 1.0
        procs = [a.popen(["python3", f"{TOOLS}/latency_client.py", "--server", "10.0.0.1", "--count", str(args.count),
                          "--start-at", f"{start_at}", "--out", f"{args.out}/rtt_{a.name}.csv"] + (["--echo-lines"] if args.echo_lines else []))
                 for a in attackers]
        for p in procs:
            p.wait()
        if args.capture_drain_s:
            time.sleep(args.capture_drain_s)  # let libpcap deliver the final kernel capture block
        stop_paced()
        for h in sats:
            h.cmd("pkill -INT ping; pkill -INT hping3")
        for a in attackers:
            a.cmd("pkill -INT tcpdump")
        time.sleep(1)
        meta = {"case": args.case, "count": args.count, "saturators": args.saturators,
                "workload": "echo_lines" if args.echo_lines else "paper",
                "capture_snaplen": args.capture_snaplen,
                "capture_drain_s": args.capture_drain_s,
                "icmp_fastpath": args.icmp_fastpath,
                "sat_payload": args.sat_payload, "sat_mode": args.sat_mode, "sat_preload": args.sat_preload, "sat_interval": args.sat_interval, "delay": args.delay, "controller_ip": ctrl_ip,
                "attackers": [a.name for a in attackers], "finished": time.time()}
        with open(f"{args.out}/meta.json", "w") as fh:
            json.dump(meta, fh, indent=2)
        subprocess.run(f"ovs-ofctl -O OpenFlow13 dump-flows s1 > {args.out}/flows.txt; "
                       f"ovs-ofctl -O OpenFlow13 dump-ports s1 > {args.out}/ports.txt", shell=True)
    finally:
        stop_paced()
        for h in (h1, h2):
            h.cmd("pkill -f echo_server.py")
        net.stop()
        subprocess.run("ip link del ids0 2>/dev/null", shell=True)


if __name__ == "__main__":
    main()
