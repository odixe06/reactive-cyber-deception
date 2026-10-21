#!/usr/bin/env python3
"""Exp1, encrypted and adaptive-window protocols (paper §4.2.3, Table 2), inside the lab container.

Same Mininet topology as exp1.py (victim h1 and honey h2 share 10.0.0.1 / :01, attacker a1 behind
150 ms netem). One protocol per run, as three independent flows:
    ssh   SSH tunnelled in TLS by stunnel (a1 stunnel client -> 10.0.0.1:4433 -> sshd), bulk upload
    h2    HTTP/2 over TLS served by nginx, repeated downloads on one connection (h2load)
    mqtt  continuous MQTT publish feed to mosquitto (paho, QoS 0)
Victim and honey run identical services with identical keys and certificates, as a clone would.
The Snort MIGRATE rule (100th client PSH/ACK) triggers the redirection; a1-side PCAP is analysed by
rcd.netexp.analyze_exp1_tls.

    docker exec rcd-lab python3 /work/lab/exp1_tls.py --proto ssh --out /work/results/exp1_tls/ssh_r1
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
from mininet.link import Link, TCIntf  # noqa: E402
from mininet.log import setLogLevel  # noqa: E402
from mininet.net import Mininet  # noqa: E402
from mininet.node import OVSSwitch, RemoteController  # noqa: E402

KEYS = "/work/results/exp1_tls/keys"   # shared by victim and honey (the clone has the same identity)
RATE = {"ssh": "10mbit", "h2": "52mbit", "mqtt": "10mbit"}   # attacker link rate (Th of Table 2 ~9.9 / 51 / 1.2)


def prepare_keys():
    os.makedirs(KEYS, exist_ok=True)
    steps = {
        "cert.pem": f"openssl req -x509 -newkey rsa:2048 -nodes -days 365 -subj /CN=files.corp.local "
                    f"-keyout {KEYS}/key.pem -out {KEYS}/cert.pem >/dev/null 2>&1",
        "ssh_host_ed25519_key": f"ssh-keygen -q -t ed25519 -N '' -f {KEYS}/ssh_host_ed25519_key",
        "client_key": f"ssh-keygen -q -t ed25519 -N '' -f {KEYS}/client_key",
        "blob.bin": f"head -c 256K /dev/urandom > {KEYS}/blob.bin",
    }
    for name, cmd in steps.items():
        if not os.path.exists(f"{KEYS}/{name}"):
            subprocess.run(cmd, shell=True, check=True)
    subprocess.run("id corp >/dev/null 2>&1 || useradd -m -s /bin/bash corp; mkdir -p /home/corp/.ssh /run/sshd && "
                   f"cp {KEYS}/client_key.pub /home/corp/.ssh/authorized_keys && chown -R corp /home/corp/.ssh && "
                   "chmod 700 /home/corp/.ssh && chmod 600 /home/corp/.ssh/authorized_keys", shell=True, check=True)


def start_services(h, name, out):
    """sshd + stunnel server + nginx (h2) + mosquitto, bound to 10.0.0.1 inside host h."""
    d = f"/tmp/{name}"
    h.cmd(f"mkdir -p {d}")
    h.cmd(f"/usr/sbin/sshd -o ListenAddress=10.0.0.1 -o HostKey={KEYS}/ssh_host_ed25519_key "
          f"-o PidFile={d}/sshd.pid -o PasswordAuthentication=no -E {out}/{name}_sshd.log")
    with open(f"{d}/stunnel.conf", "w") as fh:  # sshd listens on 10.0.0.1 only
        fh.write(f"pid = {d}/stunnel.pid\nforeground = no\n[ssh]\naccept = 10.0.0.1:4433\n"
                 f"connect = 10.0.0.1:22\ncert = {KEYS}/cert.pem\nkey = {KEYS}/key.pem\n")
    h.cmd(f"stunnel {d}/stunnel.conf")
    with open(f"{d}/nginx.conf", "w") as fh:
        fh.write(f"pid {d}/nginx.pid;\nerror_log {out}/{name}_nginx_error.log;\nevents {{}}\nhttp {{\n"
                 f"  access_log {out}/{name}_nginx_access.log;\n"
                 f"  server {{ listen 10.0.0.1:8443 ssl http2; ssl_certificate {KEYS}/cert.pem; "
                 f"ssl_certificate_key {KEYS}/key.pem; root {KEYS}; keepalive_requests 100000; }}\n}}\n")
    h.cmd(f"nginx -c {d}/nginx.conf")
    with open(f"{d}/mosquitto.conf", "w") as fh:
        fh.write(f"user root\nlistener 1883 10.0.0.1\nallow_anonymous true\npid_file {d}/mosquitto.pid\n"
                 f"log_dest file {out}/{name}_mosquitto.log\nmax_keepalive 600\n")
    h.cmd(f"mosquitto -d -c {d}/mosquitto.conf")


def stop_services(h, name):
    d = f"/tmp/{name}"
    for pid in ("sshd", "stunnel", "nginx", "mosquitto"):
        h.cmd(f"kill $(cat {d}/{pid}.pid 2>/dev/null) 2>/dev/null")


def workload(a, proto, out, seconds):
    if proto == "ssh":
        with open("/tmp/a1_stunnel.conf", "w") as fh:
            fh.write("pid = /tmp/a1_stunnel.pid\nforeground = no\nclient = yes\n[ssh]\n"
                     "accept = 127.0.0.1:2222\nconnect = 10.0.0.1:4433\n")
        a.cmd("stunnel /tmp/a1_stunnel.conf; sleep 1")
        cmd = (f"timeout {seconds} sh -c 'cat /dev/urandom | ssh -p 2222 -i {KEYS}/client_key "
               f"-o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o ServerAliveInterval=5 "
               f"corp@127.0.0.1 \"cat > /dev/null\"' > {out}/client.log 2>&1")
    elif proto == "h2":
        cmd = (f"timeout {seconds} h2load -n 100000 -c 1 -m 1 --duration={seconds - 2} "
               f"https://10.0.0.1:8443/blob.bin > {out}/client.log 2>&1")
    else:
        cmd = f"timeout {seconds} python3 /work/rcd/netexp/mqtt_feed.py --seconds {seconds - 2} > {out}/client.log 2>&1"
    return a.popen(["bash", "-c", cmd])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--proto", choices=["ssh", "h2", "mqtt"], required=True)
    ap.add_argument("--seconds", type=int, default=60)
    ap.add_argument("--delay", default="150ms")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    setLogLevel("warning")
    prepare_keys()
    ctrl_ip = socket.gethostbyname("controller")
    subprocess.run("mn -c >/dev/null 2>&1", shell=True)
    net = Mininet(controller=None, switch=OVSSwitch, build=False, autoSetMacs=False, cleanup=True)
    net.addController("c0", controller=RemoteController, ip=ctrl_ip, port=6653)
    s1 = net.addSwitch("s1", protocols="OpenFlow13", failMode="secure", dpid="0000000000000001")
    h1 = net.addHost("h1", ip="10.0.0.1/24", mac="00:00:00:00:00:01")
    h2 = net.addHost("h2", ip="10.0.0.1/24", mac="00:00:00:00:00:01")
    a1 = net.addHost("a1", ip="10.0.0.3/24", mac="00:00:00:00:00:03")
    net.addLink(h1, s1, port2=1)
    net.addLink(h2, s1, port2=2)
    net.addLink(a1, s1, port2=3, cls=Link, cls2=TCIntf, params2={"delay": args.delay, "bw": None})
    net.build()
    try:
        net.start()
        add_ids_port()
        for node in (h1, h2, a1):
            for intf in node.intfNames():
                no_offload(node, intf)
        for p in (1, 2, 3):
            subprocess.run(f"ethtool -K s1-eth{p} {OFFLOADS} >/dev/null 2>&1", shell=True)
        # rate of the attacker link, applied on the attacker side so netem stays on the switch side
        a1.cmd(f"tc qdisc replace dev a1-eth0 root tbf rate {RATE[args.proto]} burst 64kb latency 400ms")
        if not wait_connected():
            sys.exit("switch did not connect to the controller")
        start_services(h1, "victim", args.out)
        start_services(h2, "honey", args.out)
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
                       "t_start": t0, "t_end": time.time(), "client_exit": p.returncode}, fh, indent=2)
    finally:
        stop_services(h1, "victim")
        stop_services(h2, "honey")
        net.stop()
        subprocess.run("ip link del ids0 2>/dev/null", shell=True)


if __name__ == "__main__":
    main()
