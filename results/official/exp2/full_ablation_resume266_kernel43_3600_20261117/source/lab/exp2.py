#!/usr/bin/env python3
"""Exp2 (paper §4.3): stealth redirection + copy on-demand with KVM, no LLM.

    s1 port 1   victim VM (QEMU-KVM, 10.0.0.1 / 00:00:00:00:00:01, golden image overlay)
    s1 port 3   a1 attacker 10.0.0.3, netem 150 ms on the switch side
    s1 port 4   ids0 mirror port (Snort)
    s1 port 20+ clones created on demand by clone_manager when Snort raises MIGRATE (packet 100)

    docker exec rcd-lab python3 /work/lab/exp2.py --count 400 --out /work/results/official/exp2/async_r1
"""
import argparse
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(__file__))
from exp1 import OFFLOADS, add_ids_port, wait_connected  # noqa: E402
from mininet.link import Link, TCIntf  # noqa: E402
from mininet.log import setLogLevel  # noqa: E402
from mininet.net import Mininet  # noqa: E402
from mininet.node import OVSSwitch, RemoteController  # noqa: E402

CM = "http://127.0.0.1:8081"


def http(method, path, timeout=240):
    req = urllib.request.Request(CM + path, method=method, data=b"{}" if method == "POST" else None,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", type=int, default=125, help="Fig. 5: ~125 packets")
    ap.add_argument("--delay", default="150ms")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    setLogLevel("warning")
    ctrl_ip = socket.gethostbyname("controller")
    subprocess.run("mn -c >/dev/null 2>&1; pkill -f qemu-system; pkill -f 'uvicorn clone_manager'", shell=True)
    net = Mininet(controller=None, switch=OVSSwitch, build=False, autoSetMacs=False, cleanup=True)
    net.addController("c0", controller=RemoteController, ip=ctrl_ip, port=6653)
    s1 = net.addSwitch("s1", protocols="OpenFlow13", failMode="secure", dpid="0000000000000001")
    a1 = net.addHost("a1", ip="10.0.0.3/24", mac="00:00:00:00:00:03")
    net.addLink(a1, s1, port2=3, cls=Link, cls2=TCIntf, params2={"delay": args.delay})
    net.build()
    cm = None
    try:
        net.start()
        add_ids_port()
        a1.cmd(f"ethtool -K a1-eth0 {OFFLOADS} >/dev/null 2>&1")
        subprocess.run(f"ethtool -K s1-eth3 {OFFLOADS} >/dev/null 2>&1", shell=True)
        if not wait_connected():
            sys.exit("switch did not connect to the controller")
        cm = subprocess.Popen(["uvicorn", "clone_manager:app", "--host", "0.0.0.0", "--port", "8081",
                               "--log-level", "warning"], cwd="/work/lab",
                              stdout=open(f"{args.out}/clone_manager.log", "w"), stderr=subprocess.STDOUT)
        for _ in range(100):
            try:
                http("GET", "/instances", timeout=1)
                break
            except OSError:
                time.sleep(0.1)
        victim = http("POST", "/instances/victim")
        print(f"victim ready in {victim['kpi2_ready_s']} s", flush=True)
        time.sleep(2)
        a1.cmd(f"tcpdump -i a1-eth0 -s 128 -U -w {args.out}/a1.pcap tcp port 11111 >/dev/null 2>&1 &")
        time.sleep(1)
        p = a1.popen(["python3", "/work/rcd/netexp/latency_client.py", "--server", "10.0.0.1",
                      "--count", str(args.count), "--timeout", "60", "--out", f"{args.out}/rtt_a1.csv"])
        p.wait()
        time.sleep(2)  # libpcap delivers a block after up to 1 s; stopping earlier drops the tail of the flow
        a1.cmd("pkill -INT tcpdump")
        insts = http("GET", "/instances")
        with open(f"{args.out}/instances.json", "w") as fh:
            json.dump(insts, fh, indent=2)
        with open(f"{args.out}/meta.json", "w") as fh:
            json.dump({"count": args.count, "delay": args.delay, "finished": time.time(),
                       "vm_mem_mb": int(os.environ.get("RCD_VM_MEM_MB", "2048")),
                       "direct_boot": os.environ.get("RCD_VM_DIRECT_BOOT"),
                       "golden_image": os.environ.get("RCD_GOLDEN_IMAGE", "/work/lab/images/victim-golden.qcow2")}, fh, indent=2)
        # server-side logs of each VM, read through the management network
        key = "/work/results/keys/client_key"
        for name, i in insts.items():
            ssh = (f"ssh -i {key} -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null "
                   f"-o ConnectTimeout=5 corp@{i['mgmt_ip']}")
            subprocess.run(f"{ssh} cat /var/log/rcd/server.csv > {args.out}/{name}_server.csv 2>/dev/null", shell=True)
            # what an attacker would find on this machine (honeydata on clones, real files on the victim)
            os.makedirs(f"{args.out}/{name}_files", exist_ok=True)
            subprocess.run(f"{ssh} 'tar -C /srv/corp -cf - .' | tar -C {args.out}/{name}_files -xf -", shell=True)
    finally:
        if cm:
            try:
                for name in list(http("GET", "/instances", timeout=5)):
                    http("DELETE", f"/instances/{name}", timeout=5)
            except OSError:
                pass
            cm.terminate()
        subprocess.run("pkill -f qemu-system", shell=True)
        net.stop()
        subprocess.run("ip link del ids0 2>/dev/null", shell=True)


if __name__ == "__main__":
    main()
