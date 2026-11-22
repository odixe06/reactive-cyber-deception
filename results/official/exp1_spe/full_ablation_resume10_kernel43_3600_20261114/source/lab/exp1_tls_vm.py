#!/usr/bin/env python3
"""Exp1 §4.2.3 trial (user, 2026-10-22; not part of the official results): the encrypted session moves to the
honey by QEMU live migration of the whole victim VM instead of CRIU.

CRIU restores a process's TCP sockets but not the kernel's dynamic TCP state (the restored sockets ACK every
segment, docs/findings.md), which the attacker can see. Here the services of lab/exp1_tls.py run in a VM
(lab/vm/build_tls_golden.sh) whose data NIC is OVS port 1 (victim); a second QEMU waits with -incoming on
port 2 (honey), same MAC and disk. The controller (experiments/exp1_spe/baseline/controller.yaml, unchanged) holds the client's packets and
calls the agent (POST lab:8082/migrate), which live-migrates the VM over a unix socket; the guest kernel, TCP
state included, resumes on the honey port. Attacker, Snort rule, workloads and capture as in exp1_tls.py.

    docker exec rcd-lab python3 /work/lab/exp1_tls_vm.py --proto ssh --out /work/results/trial/exp1_tls/vm_pre_clockfix/ssh_r1
"""
import argparse
import json
import os
import socket
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
from exp1 import OFFLOADS, add_ids_port, no_offload, wait_connected  # noqa: E402
from exp1_tls import RATE, serve_agent, shape_return_link, workload  # noqa: E402
from mininet.link import Link, TCIntf  # noqa: E402
from mininet.log import setLogLevel  # noqa: E402
from mininet.net import Mininet  # noqa: E402
from mininet.node import OVSSwitch, RemoteController  # noqa: E402

RUN = "/var/lib/rcd-vms/tls"
MEM_MB = 1024
DOWNTIME_MS = 30            # QEMU's allowed stop-and-copy pause (default 300)
# basic: the first set-up, migrates in 0.2-0.3 s. lowjitter (guest idle=poll in the image, 2 vCPUs pinned to cores
# of their own, vhost-net) was tried against +-20 ms RTT between runs, which came from WSL clock steps instead
# (docs/findings.md); with it a migration takes 0.5-1.5 s (2026-10-23)
PROFILES = {
    "basic": {"golden": "/work/lab/images/tls-golden-v1.qcow2", "smp": 1, "cpus": {}, "net": "vnet_hdr=off", "dev": ""},
    "lowjitter": {"golden": "/work/lab/images/tls-golden.qcow2", "smp": 2, "cpus": {"victim": "8-9", "honey": "10-11"},
                  "net": "vhost=on", "dev": ",csum=off,guest_csum=off,gso=off,host_tso4=off,host_tso6=off,host_ecn=off,"
                                            "host_ufo=off,guest_tso4=off,guest_tso6=off,guest_ecn=off,guest_ufo=off"},
}
PORTS = {"victim": (1, "vtls1"), "honey": (2, "vtls2")}
SERVICE_PORT = {"ssh": 4433, "h2": 8443, "mqtt": 1883}


def sh(cmd):
    return subprocess.run(cmd, shell=True, check=True, capture_output=True, text=True).stdout


class QMP:
    def __init__(self, path):
        self.s = socket.socket(socket.AF_UNIX)
        self.s.connect(path)
        self.f = self.s.makefile("rw")
        json.loads(self.f.readline())  # greeting
        self.cmd("qmp_capabilities")

    def cmd(self, name, **args):
        self.f.write(json.dumps({"execute": name, **({"arguments": args} if args else {})}) + "\n")
        self.f.flush()
        while True:
            r = json.loads(self.f.readline())
            if "event" in r:
                continue
            if "error" in r:
                raise RuntimeError(f"{name}: {r['error']}")
            return r["return"]


def qemu(name, overlay, out, prof, incoming=False):
    """One QEMU with the data NIC on its OVS port; the honey waits for the incoming migration."""
    port, tap = PORTS[name]
    pin = f"taskset -c {prof['cpus'][name]} " if name in prof["cpus"] else ""
    sh(f"{pin}qemu-system-x86_64 -enable-kvm -cpu host -m {MEM_MB} -smp {prof['smp']} -display none -daemonize "
       f"-pidfile {RUN}/{name}.pid -serial file:{out}/{name}.console.log -qmp unix:{RUN}/{name}.qmp,server=on,wait=off "
       f"-drive file={overlay},if=virtio,format=qcow2 "
       # no offloads negotiated: the guest segments itself, like the Mininet hosts with offloads off
       f"-netdev tap,id=d0,ifname={tap},script=no,downscript=no,{prof['net']} "
       f"-device virtio-net-pci,netdev=d0,mac=00:00:00:00:00:01{prof['dev']}"
       + (f" -incoming unix:{RUN}/mig.sock" if incoming else ""))
    sh(f"ethtool -K {tap} {OFFLOADS} >/dev/null 2>&1 || true; ip link set {tap} up && "
       f"ovs-vsctl add-port s1 {tap} -- set interface {tap} ofport_request={port}")


def wait_services(a, proto, timeout=180):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if a.cmd(f"timeout 1 bash -c '</dev/tcp/10.0.0.1/{SERVICE_PORT[proto]}' && echo up").strip().endswith("up"):
            return round(time.time() - t0, 1)
        time.sleep(1)
    sys.exit(f"{proto} service in the VM not reachable after {timeout} s")


def migrate():
    """Live migration victim -> honey; returns once the honey's guest runs."""
    t0 = time.time()
    src, dst = QMP(f"{RUN}/victim.qmp"), QMP(f"{RUN}/honey.qmp")
    src.cmd("migrate-set-parameters", **{"max-bandwidth": 8 * 2**30, "downtime-limit": DOWNTIME_MS})
    src.cmd("migrate", uri=f"unix:{RUN}/mig.sock")
    while (st := src.cmd("query-migrate"))["status"] not in ("completed", "failed", "cancelled"):
        time.sleep(0.002)
    while st["status"] == "completed" and dst.cmd("query-status")["status"] != "running":
        time.sleep(0.002)
    return {"ok": st["status"] == "completed", "wall_s": round(time.time() - t0, 3),
            "total_ms": st.get("total-time"), "downtime_ms": st.get("downtime"), "setup_ms": st.get("setup-time"),
            "ram_mb": round(st.get("ram", {}).get("transferred", 0) / 2**20, 1), "error": st.get("error-desc")}


def stop_vms():
    for name, (_, tap) in PORTS.items():
        subprocess.run(f"kill $(cat {RUN}/{name}.pid 2>/dev/null) 2>/dev/null; ovs-vsctl --if-exists del-port s1 {tap}",
                       shell=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--proto", choices=["ssh", "h2", "mqtt"], required=True)
    ap.add_argument("--seconds", type=int, default=60)
    ap.add_argument("--delay", default="150ms")
    ap.add_argument("--out", required=True)
    ap.add_argument("--profile", choices=sorted(PROFILES), default="basic")
    args = ap.parse_args()
    prof = PROFILES[args.profile]
    os.makedirs(args.out, exist_ok=True)
    setLogLevel("warning")
    subprocess.run(f"mkdir -p {RUN} && rm -f {RUN}/*", shell=True)
    ctrl_ip = socket.gethostbyname("controller")
    subprocess.run("mn -c >/dev/null 2>&1", shell=True)
    net = Mininet(controller=None, switch=OVSSwitch, build=False, autoSetMacs=False, cleanup=True)
    net.addController("c0", controller=RemoteController, ip=ctrl_ip, port=6653)
    s1 = net.addSwitch("s1", protocols="OpenFlow13", failMode="secure", dpid="0000000000000001")
    a1 = net.addHost("a1", ip="10.0.0.3/24", mac="00:00:00:00:00:03")
    net.addLink(a1, s1, port2=3, cls=Link, cls2=TCIntf, params2={"delay": args.delay, "bw": None})
    net.build()
    agent = None
    try:
        net.start()
        add_ids_port()
        no_offload(a1, "a1-eth0")
        subprocess.run(f"ethtool -K s1-eth3 {OFFLOADS} >/dev/null 2>&1", shell=True)
        a1.cmd(f"tc qdisc replace dev a1-eth0 root tbf rate {RATE[args.proto]} burst 64kb latency 400ms")
        shape_return_link(args.proto, args.delay)
        if not wait_connected():
            sys.exit("switch did not connect to the controller")
        overlay = f"{RUN}/disk.qcow2"
        sh(f"qemu-img create -q -f qcow2 -b {prof['golden']} -F qcow2 {overlay}")
        qemu("victim", overlay, args.out, prof)
        qemu("honey", overlay, args.out, prof, incoming=True)
        boot_s = wait_services(a1, args.proto)
        agent = serve_agent(migrate, args.out)
        time.sleep(3)
        a1.cmd(f"tcpdump -i a1-eth0 -s 96 -U -w {args.out}/a1.pcap 'host 10.0.0.1 and tcp' >/dev/null 2>&1 &")
        time.sleep(1)
        t0 = time.time()
        p = workload(a1, args.proto, args.out, args.seconds)
        p.wait()
        a1.cmd("pkill -INT tcpdump; kill $(cat /tmp/a1_stunnel.pid 2>/dev/null) 2>/dev/null")
        time.sleep(1)
        with open(f"{args.out}/meta.json", "w") as fh:
            json.dump({"proto": args.proto, "seconds": args.seconds, "delay": args.delay, "rate": RATE[args.proto],
                       "h2_streams": int(os.environ.get("RCD_H2_STREAMS", "1")),
                       "duplex_rate": os.environ.get("RCD_DUPLEX_RATE") == "1",
                       "t_start": t0, "t_end": time.time(), "client_exit": p.returncode,
                       "vm": {"profile": args.profile, "mem_mb": MEM_MB, "smp": prof["smp"],
                              "downtime_limit_ms": DOWNTIME_MS, "boot_s": boot_s}}, fh, indent=2)
    finally:
        stop_vms()
        if agent:
            agent.shutdown()
        net.stop()
        subprocess.run("ip link del ids0 2>/dev/null", shell=True)


if __name__ == "__main__":
    main()
