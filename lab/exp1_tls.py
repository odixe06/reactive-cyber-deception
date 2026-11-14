#!/usr/bin/env python3
"""Exp1, encrypted and adaptive-window protocols (paper §4.2.3, Table 2), inside the lab container.

Same Mininet topology as exp1.py (victim h1 and honey h2 share 10.0.0.1 / :01, attacker a1 behind
150 ms netem). One protocol per run, as three independent flows:
    ssh   SSH tunnelled in TLS by stunnel (a1 stunnel client -> 10.0.0.1:4433 -> sshd), bulk upload
    h2    HTTP/2 over TLS served by nginx, repeated downloads on one connection (h2load)
    mqtt  continuous MQTT publish feed to mosquitto (paho, QoS 0)
The service runs on the victim under one supervisor process tree; the honey starts empty. The Snort
MIGRATE rule (100th client PSH/ACK) makes the controller (config experiments/exp1_spe/baseline/controller.yaml) hold the client's packets
and call this script's agent (POST lab:8082/migrate), which moves the tree with its TCP sockets to the
honey with CRIU, so the application session continues there. a1-side PCAP is analysed by
rcd.netexp.analyze_exp1_tls.

    docker exec rcd-lab python3 /work/lab/exp1_tls.py --proto ssh --out /work/results/official/exp1_tls/ssh_r1
"""
import argparse
import ctypes
import filecmp
import json
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(__file__))
from exp1 import OFFLOADS, add_ids_port, no_offload, wait_connected  # noqa: E402
from mininet.link import Link, TCIntf  # noqa: E402
from mininet.log import setLogLevel  # noqa: E402
from mininet.net import Mininet  # noqa: E402
from mininet.node import OVSSwitch, RemoteController  # noqa: E402

KEYS = "/work/results/keys"   # shared by victim and honey (the clone has the same identity)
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


SVC = "/dev/shm/rcd-svc"        # service configs, pid and log files (tmpfs: the same path after the move)
IMG = "/dev/shm/rcd-criu"       # CRIU images
PER_TREE_MQTT = False           # trial A: broker config/log inside SVC, so two trees never share an open log file


def start_services(h, proto, service_ip="10.0.0.1"):
    """The protocol's service under one supervisor process tree (bound to 10.0.0.1) inside host h, so
    CRIU can move the whole tree. stunnel forwards to sshd over the host's own address."""
    subprocess.run(f"rm -rf {SVC} && mkdir -p {SVC}", shell=True, check=True)
    if proto == "ssh":
        with open(f"{SVC}/stunnel.conf", "w") as fh:
            fh.write(f"pid =\nforeground = yes\noutput = {SVC}/stunnel.log\n[ssh]\naccept = {service_ip}:4433\nconnect = {service_ip}:22\n"
                     f"cert = {KEYS}/cert.pem\nkey = {KEYS}/key.pem\n")
        cmds = [f"/usr/sbin/sshd -D -o ListenAddress={service_ip} -o HostKey={KEYS}/ssh_host_ed25519_key "
                f"-o PidFile={SVC}/sshd.pid -o PasswordAuthentication=no -E {SVC}/sshd.log",
                f"stunnel {SVC}/stunnel.conf"]
    elif proto == "h2":
        request_limit = os.environ.get("RCD_H2_MAX_REQUESTS")
        http2_limit = f"http2_max_requests {int(request_limit)};\n" if request_limit else ""
        with open(f"{SVC}/nginx.conf", "w") as fh:
            fh.write(f"pid {SVC}/nginx.pid;\nerror_log {SVC}/nginx_error.log;\nevents {{}}\nhttp {{\n"
                     f"  access_log off;\n"
                     f"  {http2_limit}"
                     f"  server {{ listen {service_ip}:8443 ssl http2; ssl_certificate {KEYS}/cert.pem; "
                     f"ssl_certificate_key {KEYS}/key.pem; root {KEYS}; keepalive_requests 100000; }}\n}}\n")
        cmds = [f"nginx -c {SVC}/nginx.conf -g 'daemon off;'"]
    else:
        # Native Ubuntu's mosquitto AppArmor profile permits these standard paths.
        conf, log = (f"{SVC}/mosquitto.conf", f"{SVC}/mosquitto.log") if PER_TREE_MQTT else \
            ("/etc/mosquitto/conf.d/rcd.conf", "/var/log/mosquitto/mosquitto.log")
        with open(conf, "w") as fh:
            fh.write(f"user root\nlistener 1883 {service_ip}\nallow_anonymous true\n"
                     f"log_dest file {log}\nmax_keepalive 600\n")
        broker = "/usr/sbin/mosquitto"
        if os.environ.get("RCD_MQTT_CRIU_COMPAT") == "1":
            # Trial: dedicated lab executable inherits the container's unconfined profile.
            # The host's path-attached mosquitto profile blocks CRIU's transport socket.
            broker = "/usr/local/libexec/rcd-mosquitto"
            os.makedirs(os.path.dirname(broker), exist_ok=True)
            if not (os.path.exists(broker) and filecmp.cmp("/usr/sbin/mosquitto", broker, shallow=False)):
                shutil.copy2("/usr/sbin/mosquitto", broker)  # a running second tree's broker cannot be overwritten
        cmds = [f"{broker} -c {conf}"]
    with open(f"{SVC}/supervisor.sh", "w") as fh:
        fh.write("".join(f"{c} &\n" for c in cmds) + "wait\n")
    # no shared stdout file: bash reports the killed jobs after the dump, and CRIU refuses to restore a
    # file whose size changed since the dump; each service writes its own log
    return h.popen(["bash", f"{SVC}/supervisor.sh"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL).pid


def tree(pid):
    """pid and its descendants."""
    out = [pid]
    for t in os.listdir(f"/proc/{pid}/task"):
        with open(f"/proc/{pid}/task/{t}/children") as fh:
            for c in fh.read().split():
                out += tree(int(c))
    return out


def migrate(victim, honey, root, out):
    """criu dump inside the victim's network and mount namespaces (Mininet gives each host its own mount
    namespace; from outside it CRIU would have to dump the mount tree and fails on Docker's bind mounts),
    criu restore inside the honey's: same address, sockets keep their sequence numbers and timestamps."""
    subprocess.run(f"rm -rf {IMG} && mkdir -p {IMG}", shell=True, check=True)
    pids = tree(root)
    t0 = time.time()
    d = subprocess.run(f"nsenter -t {victim.pid} -n -m criu dump -t {root} -D {IMG} --tcp-established "
                       f"-v4 -o dump.log", shell=True, capture_output=True, text=True)
    if d.returncode == 0:  # only a successful dump kills the tree; failure leaves services alive
        for pid in pids:  # free their PIDs before the restore recreates them
            try:
                os.waitpid(pid, 0)
            except ChildProcessError:
                pass
    t1 = time.time()
    r = subprocess.run(f"nsenter -t {honey.pid} -n -m criu restore -D {IMG} --tcp-established -d "
                       f"-v4 -o restore.log", shell=True, capture_output=True, text=True) if d.returncode == 0 else d
    t2 = time.time()
    subprocess.run(f"cp {IMG}/dump.log {out}/criu_dump.log; cp {IMG}/restore.log {out}/criu_restore.log", shell=True)
    size = sum(os.path.getsize(os.path.join(IMG, f)) for f in os.listdir(IMG))
    return {"ok": d.returncode == 0 and r.returncode == 0, "dump_s": round(t1 - t0, 3),
            "restore_s": round(t2 - t1, 3), "images_mb": round(size / 2**20, 2)}


def serve_agent(do_migrate, out, port=8082):
    """POST /migrate from the controller (lab:8082) -> do_migrate(); result logged to <out>/migrate.json."""
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            info = do_migrate() if self.path == "/migrate" else {"ok": False, "error": "path"}
            with open(f"{out}/migrate.json", "a") as fh:
                fh.write(json.dumps({"t": time.time(), **info}) + "\n")
            body = json.dumps(info).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass
    srv = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def stop_services(root, out, proto=None):
    """The tree keeps its process group across the move (CRIU restores pgid/sid)."""
    subprocess.run(f"kill -TERM -{root} 2>/dev/null; sleep 1; kill -KILL -{root} 2>/dev/null; "
                   f"cp {SVC}/*.log {out}/ 2>/dev/null", shell=True)
    if proto == "mqtt" and not PER_TREE_MQTT:
        subprocess.run(f"cp /var/log/mosquitto/mosquitto.log {out}/mosquitto.log 2>/dev/null", shell=True)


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
        cmd = (f"timeout {seconds} h2load -n 100000 -c 1 -m {int(os.environ.get('RCD_H2_STREAMS', '1'))} --duration={seconds - 2} "
               f"https://10.0.0.1:8443/blob.bin > {out}/client.log 2>&1")
    else:
        nodelay = " --nodelay" if os.environ.get("RCD_MQTT_NODELAY") == "1" else ""
        single_loop = " --single-loop" if os.environ.get("RCD_MQTT_SINGLE_LOOP") == "1" else ""
        timing = f" --timing-out {out}/publish_timing.csv" if os.environ.get("RCD_MQTT_TIMING") == "1" else ""
        poll_after = " --poll-after-publish" if os.environ.get("RCD_MQTT_POLL_AFTER") == "1" else ""
        slack = " --low-timer-slack" if os.environ.get("RCD_MQTT_LOW_SLACK") == "1" else ""
        cmd = f"timeout {seconds} python3 /work/rcd/netexp/mqtt_feed.py --seconds {seconds - 2}{nodelay}{single_loop}{timing}{poll_after}{slack} > {out}/client.log 2>&1"
    return a.popen(["bash", "-c", cmd])


def shape_return_link(proto, delay):
    """Opt-in trial: shape server-to-attacker traffic while retaining its netem delay."""
    if os.environ.get("RCD_DUPLEX_RATE") != "1":
        return
    if os.environ.get("RCD_SERIAL_RATE") == "1":
        subprocess.run(f"tc qdisc replace dev s1-eth3 root handle 10: netem limit 4096 "
                       f"delay {delay} rate {RATE[proto]}", shell=True, check=True)
        return
    subprocess.run(f"tc qdisc replace dev s1-eth3 root handle 1: tbf rate {RATE[proto]} burst 64kb latency 400ms && "
                   f"tc qdisc add dev s1-eth3 parent 1:1 handle 10: netem delay {delay}", shell=True, check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--proto", choices=["ssh", "h2", "mqtt"], required=True)
    ap.add_argument("--seconds", type=int, default=60)
    ap.add_argument("--delay", default="150ms")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    # child subreaper: the service tree killed by criu dump is reparented here and reaped (PID 1 of the lab
    # container is `sleep infinity`, which leaves zombies holding the PIDs the restore needs)
    ctypes.CDLL("libc.so.6", use_errno=True).prctl(36, 1)   # PR_SET_CHILD_SUBREAPER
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
    root = agent = None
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
        shape_return_link(args.proto, args.delay)
        if not wait_connected():
            sys.exit("switch did not connect to the controller")
        root = start_services(h1, args.proto)   # the honey starts empty and receives the moved service
        agent = serve_agent(lambda: migrate(h1, h2, root, args.out), args.out)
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
                       "t_start": t0, "t_end": time.time(), "client_exit": p.returncode}, fh, indent=2)
    finally:
        if root:
            stop_services(root, args.out, args.proto)
        if agent:
            agent.shutdown()
        net.stop()
        subprocess.run("ip link del ids0 2>/dev/null", shell=True)


if __name__ == "__main__":
    main()
