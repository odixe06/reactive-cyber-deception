#!/usr/bin/env python3
"""KVM pilot of P1/P2/P3 (2026-10-30, outside the paper): real clone_manager, QEMU-KVM, OVS, golden image.

    docker exec rcd-lab python3 /work/lab/pilot_pipeline_guards.py --out /work/results/trial/pipeline/kvm_pilot_20261030

No Mininet/controller: the manager is driven over HTTP the way the controller does. VM 2048 MiB/1 vCPU.
P1: two concurrent /clone with one op_id; a QEMU killed during readiness (arm A original vs C full).
P2: approved honeydata hashed inside the guest (/srv/corp); PII file without gate (A) vs with gate.
P3: from the clone's shell, connections to the manager API, the victim and the Docker network (A vs B).
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

sys.path.insert(0, "/work")
from rcd.honeydata.gate import approve  # noqa: E402

CM = "http://127.0.0.1:8081"
KEY = "/work/results/keys/client_key"
RUNTIME = "/var/lib/rcd-vms"
ASSET = json.load(open("/work/lab/images/assets/victim1.json"))


def http(method, path, body=None, timeout=240):
    req = urllib.request.Request(CM + path, method=method, data=json.dumps(body or {}).encode() if method == "POST" else None,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, raw.decode()[:300]


def sh(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True).stdout.strip()


def qemu_pids():
    """Live QEMU only: -daemonize reparents QEMU to the container's PID 1, which leaves zombies."""
    rows = [l.split(None, 2) for l in sh("ps -eo pid=,stat=,args=").splitlines()]
    return [int(r[0]) for r in rows if len(r) == 3 and not r[1].startswith("Z") and r[2].startswith("qemu-system")]


def leftovers():
    return {"qemu": len(qemu_pids()), "ovs_ports": sorted(p for p in sh("ovs-vsctl list-ports s1").split() if p.startswith("vm")),
            "overlays": sorted(f for f in os.listdir(RUNTIME) if f.endswith(".qcow2")) if os.path.isdir(RUNTIME) else [],
            "taps": sorted(l.split(":")[1].strip().split("@")[0] for l in sh("ip -o link show").splitlines()
                           if l.split(":")[1].strip().startswith("vm"))}


def reset():
    sh("pkill -f '^qemu-system'; sleep 1")
    for p in sh("ovs-vsctl list-ports s1").split():
        sh(f"ovs-vsctl --if-exists del-port s1 {p}")
    for l in leftovers()["taps"]:
        sh(f"ip link del {l}")
    sh(f"rm -rf {RUNTIME}/clone* {RUNTIME}/victim* {RUNTIME}/quarantine {RUNTIME}/admission.jsonl")


class Manager:
    def __init__(self, out, tag, **env):
        reset()
        self.log = open(f"{out}/{tag}_manager.log", "w")
        self.p = subprocess.Popen(["uvicorn", "clone_manager:app", "--host", "0.0.0.0", "--port", "8081", "--log-level", "warning"],
                                  cwd="/work/lab", env={**os.environ, "PYTHONPATH": "/work", **env},
                                  stdout=self.log, stderr=subprocess.STDOUT)
        for _ in range(100):
            try:
                if http("GET", "/instances", timeout=1)[0] == 200:
                    return
            except OSError:
                time.sleep(0.1)
        raise SystemExit("manager did not start")

    def stop(self):
        self.p.terminate()
        self.p.wait()
        reset()


def guest(ip, cmd):
    return subprocess.run(["ssh", "-i", KEY, "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null",
                           "-o", "ConnectTimeout=5", f"corp@{ip}", cmd], capture_output=True, text=True, timeout=60).stdout


def concurrent(bodies):
    out, barrier = [None] * len(bodies), threading.Barrier(len(bodies))

    def go(i):
        barrier.wait()
        out[i] = http("POST", "/clone", bodies[i])
    ts = [threading.Thread(target=go, args=(i,)) for i in range(len(bodies))]
    [t.start() for t in ts]
    peak = 0
    while any(t.is_alive() for t in ts):
        peak = max(peak, len(qemu_pids()))
        time.sleep(0.05)
    return out, peak


def p1(out, arm, mode):
    rows = []
    m = Manager(out, f"p1_{arm}", RCD_CLONE_ADMISSION=mode, RCD_CLONE_BUDGET="2")
    try:
        res, peak = concurrent([{"op_id": "pilot-dup", "pillar": "A"}] * 2)
        rows.append({"arm": arm, "case": "duplicate_op_x2", "status": [r[0] for r in res],
                     "ports": [r[1].get("port") if r[0] == 200 else None for r in res], "peak_qemu": peak,
                     "instances": len(http("GET", "/instances")[1]), "after": leftovers()})
        for name in list(http("GET", "/instances")[1]):
            http("DELETE", f"/instances/{name}")
        time.sleep(1)
        rows[-1]["after_delete"] = leftovers()
        box = {}
        t = threading.Thread(target=lambda: box.update(r=http("POST", "/clone", {"op_id": "pilot-fault", "pillar": "A"})))
        t.start()
        for _ in range(200):
            if qemu_pids():
                break
            time.sleep(0.05)
        time.sleep(1.0)
        killed = qemu_pids()
        sh("kill -9 " + " ".join(map(str, killed)))
        t.join()
        time.sleep(1)
        rows.append({"arm": arm, "case": "qemu_killed_during_readiness", "killed": len(killed), "status": box["r"][0],
                     "detail": str(box["r"][1])[:200], "after": leftovers(),
                     "instances": len(http("GET", "/instances")[1])})
        st, info = http("POST", "/clone", {"op_id": "pilot-retry", "pillar": "A"})
        rows.append({"arm": arm, "case": "next_request_after_fault", "status": st,
                     "kpi2_ready_s": info.get("kpi2_ready_s") if st == 200 else None, "after": leftovers()})
    finally:
        m.stop()
    return rows


def fake_files():
    files = {}
    for d in ASSET["docs"]:
        t = d["text"]
        for i, p in enumerate(sorted(d["pii"], key=lambda p: -len(p["value"]))):
            t = t.replace(p["value"], f"Fakevalue{i}")
        files[d["name"]] = t
    return files


def p2(out):
    rows, good = [], fake_files()
    bad = {**good, ASSET["docs"][0]["name"]: good[ASSET["docs"][0]["name"]] + "\n" + ASSET["docs"][0]["pii"][0]["value"]}
    for arm, env in [("A_no_gate", {}), ("B_gate", {"RCD_ARTIFACT_GATE": "1"})]:
        m = Manager(out, f"p2_{arm}", **env)
        try:
            for case, files in [("approved_fixture", good), ("pii_fixture", bad)]:
                st, info = http("POST", "/clone", {"op_id": f"{arm}-{case}", "files": files})
                row = {"arm": arm, "case": case, "status": st, "qemu_after": len(qemu_pids())}
                if st == 200:
                    listing = guest(info["mgmt_ip"], "cd /srv/corp && sha256sum *")
                    in_guest = {l.split()[1]: l.split()[0] for l in listing.splitlines() if len(l.split()) == 2}
                    expect = {n: hashlib.sha256(t.encode()).hexdigest() for n, t in files.items()}
                    dec = approve("victim1", files, ASSET["docs"])
                    row.update(guest_files=len(in_guest), hashes_match=in_guest == expect,
                               known_value_in_guest=bool(guest(info["mgmt_ip"], f"grep -rlF {json.dumps(ASSET['docs'][0]['pii'][0]['value'])} /srv/corp")),
                               gate_would_approve=dec["approved"])
                    http("DELETE", f"/instances/{info['name']}")
                    time.sleep(1)
                else:
                    row["detail"] = str(info)[:300]
                rows.append(row)
        finally:
            m.stop()
    return rows


def p3(out):
    rows = []
    hd_ip = sh("getent hosts honeydata | awk '{print $1}'") or None
    targets = [("manager_api", "10.99.0.254", 8081), ("victim_ssh_via_mgmt", "10.99.0.1", 22),
               ("victim_service_via_mgmt", "10.99.0.1", 11111), ("docker_gateway_dns", "172.18.0.1", 53)]
    if hd_ip:
        targets.append(("honeydata_container", hd_ip, 8000))
    for arm, env in [("A_current", {}), ("B_policy", {"RCD_MGMT_POLICY": "1"})]:
        m = Manager(out, f"p3_{arm}", **env)
        try:
            st_v, victim = http("POST", "/instances/victim")
            st_c, clone = http("POST", "/clone", {"op_id": f"{arm}-p3"})
            row = {"arm": arm, "victim_status": st_v, "clone_status": st_c,
                   "readiness_s": clone.get("kpi2_ready_s") if st_c == 200 else None}
            if st_c == 200:
                probes = "; ".join(f"timeout 3 bash -c '</dev/tcp/{ip}/{port}' 2>/dev/null && echo {n}=open || echo {n}=closed"
                                   for n, ip, port in targets)
                res = guest(clone["mgmt_ip"], probes)
                row["probes"] = dict(l.split("=") for l in res.split() if "=" in l)
                row["guest_route"] = guest(clone["mgmt_ip"], "ip route")
                row["api_read"] = guest(clone["mgmt_ip"], "curl -s -m 3 http://10.99.0.254:8081/instances | head -c 120")
            rows.append(row)
        finally:
            m.stop()
            for tool in ("iptables", "ip6tables"):  # leave the container as found
                for rule in ["INPUT -i mgmt0 -j DROP", "INPUT -i mgmt0 -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT",
                             "FORWARD -i mgmt0 -j DROP", "FORWARD -o mgmt0 -j DROP"]:
                    sh(f"{tool} -D {rule}")
    return rows


def p2b(out):
    """C/I sink policy (wipe + attestation) and P1 fail-fast when QEMU dies during readiness."""
    rows, golden, exp2 = [], "/work/lab/images/victim-golden.qcow2", "/work/lab/images/victim-no-honeydata.qcow2"
    cases = [("gate_off_C_no_files", golden, {}, {"pillar": "C"}),
             ("gate_C_no_files_golden", golden, {"RCD_ARTIFACT_GATE": "1"}, {"pillar": "C"}),
             ("gate_C_no_files_exp2_image", exp2, {"RCD_ARTIFACT_GATE": "1"}, {"pillar": "C"}),
             ("gate_C_approved_files", golden, {"RCD_ARTIFACT_GATE": "1"}, {"pillar": "C", "files": fake_files()}),
             ("gate_A_no_files", golden, {"RCD_ARTIFACT_GATE": "1"}, {"pillar": "A"})]
    for case, image, env, body in cases:
        m = Manager(out, f"p2b_{case}", RCD_GOLDEN_IMAGE=image, **env)
        try:
            t = time.time()
            st, info = http("POST", "/clone", body)
            row = {"case": case, "status": st, "seconds": round(time.time() - t, 3), "qemu_after": len(qemu_pids()),
                   "instances": len(http("GET", "/instances")[1]), "after": leftovers()}
            if st == 200:
                files = guest(info["mgmt_ip"], "ls /srv/corp").split()
                row.update(guest_files=len(files), attest_s=info.get("attest_s"),
                           real_file_in_guest=bool(guest(info["mgmt_ip"], "grep -rlF " + json.dumps(
                               ASSET["docs"][0]["pii"][0]["value"]) + " /srv/corp")))
            else:
                row["detail"] = str(info)[:300]
            rows.append(row)
            print(json.dumps(row), flush=True)
        finally:
            m.stop()
    m = Manager(out, "p2b_failfast", RCD_GOLDEN_IMAGE=exp2, RCD_CLONE_ADMISSION="full")
    try:
        box = {}
        th = threading.Thread(target=lambda: box.update(r=http("POST", "/clone", {"op_id": "ff", "pillar": "A"})))
        th.start()
        while not qemu_pids():
            time.sleep(0.05)
        time.sleep(1.0)
        sh("kill -9 " + " ".join(map(str, qemu_pids())))
        t_kill = time.time()
        th.join()
        rows.append({"case": "failfast_qemu_killed", "status": box["r"][0], "seconds_after_kill": round(time.time() - t_kill, 3),
                     "detail": str(box["r"][1])[:200], "after": leftovers()})
        print(json.dumps(rows[-1]), flush=True)
    finally:
        m.stop()
    return rows


def p4hd(out, restore_dir="/work/lab/images/restore/golden-wiped-v1",
         golden="/work/lab/images/victim-golden-restore.qcow2"):
    """P4 + honeydata: restored clone from a wiped snapshot gets approved files on a hot-plugged disk."""
    rows, good = [], fake_files()
    bad = {**good, ASSET["docs"][0]["name"]: good[ASSET["docs"][0]["name"]] + "\n" + ASSET["docs"][0]["pii"][0]["value"]}
    plan = [(rep, arm) for rep in range(3) for arm in (["cold_files", "restore_files"] if rep % 2 == 0
                                                        else ["restore_files", "cold_files"])]
    plan += [(0, "restore_no_files"), (0, "restore_pii_files")]
    for rep, arm in plan:
        env = {"RCD_GOLDEN_IMAGE": golden, "RCD_ARTIFACT_GATE": "1"}
        if arm.startswith("restore"):
            env["RCD_CLONE_RESTORE"] = restore_dir
        files = {"cold_files": good, "restore_files": good, "restore_no_files": None, "restore_pii_files": bad}[arm]
        m = Manager(out, f"p4hd_{arm}_r{rep + 1}", **env)
        try:
            t = time.time()
            st, info = http("POST", "/clone", {"pillar": "C", **({"files": files} if files else {})})
            row = {"rep": rep + 1, "arm": arm, "status": st, "seconds": round(time.time() - t, 3),
                   "qemu_after": len(qemu_pids())}
            if st == 200:
                row.update({k: info.get(k) for k in ["kpi2_ready_s", "clock_sync_s", "attest_s", "kpi1_rss_mb_peak"]},
                           guest_files=len(guest(info["mgmt_ip"], "ls /srv/corp").split()),
                           real_value_in_guest=bool(guest(info["mgmt_ip"], "grep -rlF " + json.dumps(
                               ASSET["docs"][0]["pii"][0]["value"]) + " /srv/corp")))
            else:
                row["detail"] = str(info)[:300]
            rows.append(row)
            print(json.dumps(row), flush=True)
        finally:
            m.stop()
    return rows


def p4(out, restore_dir, golden="/work/lab/images/victim-no-honeydata.qcow2"):
    rows = []
    for rep in range(3):
        for arm in (["coldboot", "restore"] if rep % 2 == 0 else ["restore", "coldboot"]):
            env = {"RCD_GOLDEN_IMAGE": golden}
            if arm == "restore":
                env["RCD_CLONE_RESTORE"] = restore_dir
            m = Manager(out, f"p4_{arm}_r{rep + 1}", **env)
            try:
                st, info = http("POST", "/clone", {"pillar": "A"})
                row = {"rep": rep + 1, "arm": arm, "status": st}
                if st == 200:
                    g = guest(info["mgmt_ip"], "date +%s.%N; systemctl is-active rcd-echo ssh; cat /etc/machine-id")
                    lines = g.split()
                    row.update({k: info.get(k) for k in ["kpi2_ready_s", "boot_s", "clock_sync_s", "kpi1_rss_mb_at_ready", "kpi1_rss_mb_peak"]},
                               guest_clock_offset_s=round(float(lines[0]) - time.time(), 3) if lines else None,
                               services=lines[1:3], machine_id=lines[3] if len(lines) > 3 else None)
                    time.sleep(3)
                    later = guest(info["mgmt_ip"], "date +%s.%N").split()
                    row["guest_clock_offset_after_3s"] = round(float(later[0]) - time.time(), 3) if later else None
                else:
                    row["detail"] = str(info)[:300]
                rows.append(row)
                print(json.dumps(row), flush=True)
            finally:
                m.stop()
    return rows


def p4id(out, restore_dir="/work/lab/images/restore/golden-wiped-id-v1",
         golden="/work/lab/images/victim-golden-restore-id.qcow2"):
    """P4 per-clone identity: 3 restored clones at once, each on its own mgmt MAC/IP with a reseeded RNG."""
    rows = []
    env = {"RCD_GOLDEN_IMAGE": golden, "RCD_CLONE_RESTORE": restore_dir, "RCD_RESTORE_IDENTITY": "1",
           "RCD_CLONE_ADMISSION": "full", "RCD_CLONE_BUDGET": "3", "RCD_ARTIFACT_GATE": "1", "RCD_MGMT_POLICY": "1"}
    pii = ASSET["docs"][0]["pii"][0]["value"]
    for rep in range(3):
        m = Manager(out, f"p4id_r{rep + 1}", **env)
        try:
            t = time.time()
            res, peak = concurrent([{"pillar": "C", "files": fake_files(), "op_id": f"r{rep}-{i}"} for i in range(3)])
            row = {"rep": rep + 1, "seconds": round(time.time() - t, 3), "peak_qemu": peak,
                   "status": [s for s, _ in res], "clones": []}
            ok = [i for s, i in res if s == 200]
            for info in ok:
                g = guest(info["mgmt_ip"], "ip -o link show | grep -o '52:54:00:99:00:..'; cat /run/rcd-idwatch.log; "
                          "cut -d' ' -f1 /proc/uptime; cat /proc/sys/kernel/random/boot_id; ls /srv/corp | wc -l; "
                          f"grep -rlF {json.dumps(pii)} /srv/corp | wc -l").split("\n")
                peers = [o["mgmt_ip"] for o in ok if o is not info]
                reach = guest(info["mgmt_ip"], "for p in " + " ".join(peers) +
                              "; do timeout 2 bash -c \"</dev/tcp/$p/22\" 2>/dev/null && echo open || echo closed; done").split()
                log = dict(kv.split("=") for kv in g[1].split()) if len(g) > 1 and "=" in g[1] else {}
                row["clones"].append({"port": info["port"], "mgmt_ip": info["mgmt_ip"], "kpi2_ready_s": info["kpi2_ready_s"],
                                      "clock_sync_s": info.get("clock_sync_s"), "attest_s": info.get("attest_s"),
                                      "mac": g[0], "rng_before": log.get("before"), "rng_after": log.get("after"),
                                      "uptime_s": g[2] if len(g) > 2 else None, "boot_id": g[3] if len(g) > 3 else None,
                                      "corp_files": g[4] if len(g) > 4 else None,
                                      "real_value_files": g[5] if len(g) > 5 else None, "peer_ssh": reach, "raw": g})
            row["detail"] = [str(i)[:200] for s, i in res if s != 200]
            rows.append(row)
            print(json.dumps(row), flush=True)
        finally:
            m.stop()
    return rows


def smaps(pid):
    """QEMU RSS split: guest RAM (the anon mapping of -m size), other anon (heap, fw_cfg copies), file-backed."""
    parts, cur = {"guest_ram": 0, "other_anon": 0, "file": 0}, None
    biggest = []
    for line in open(f"/proc/{pid}/smaps"):
        f = line.split()
        if "-" in f[0] and not f[0].endswith(":"):
            lo, hi = (int(x, 16) for x in f[0].split("-"))
            cur = {"size": hi - lo, "path": f[5] if len(f) > 5 else ""}
        elif f[0] == "Rss:":
            rss = int(f[1]) * 1024
            path = cur["path"]
            kind = ("guest_ram" if cur["size"] >= 2048 * 2**20 and not path.startswith("/") else
                    "file" if path.startswith("/") else "other_anon")
            parts[kind] += rss
            biggest.append((rss, path or "[anon]", cur["size"]))
    out = {k: round(v / 2**20, 1) for k, v in parts.items()}
    out["top"] = [[round(r / 2**20, 1), p, round(s / 2**20, 1)] for r, p, s in sorted(biggest, reverse=True)[:6]]
    return out


def rss(out, golden="/work/lab/images/victim-no-honeydata.qcow2"):
    """Diagnose the +10.55% QEMU RSS of direct kernel + quiet (quiet_console_resumed_20261027): which mappings grow."""
    dirs = {"bios": None, "direct": "/work/lab/images/exp2-direct-boot",
            "direct_quiet": "/work/results/trial/exp2/quiet_console_20261027/raw/boot"}
    rows = []
    for rep in range(3):
        arms = list(dirs)[rep:] + list(dirs)[:rep]
        for arm in arms:
            env = {"RCD_GOLDEN_IMAGE": golden, **({"RCD_VM_DIRECT_BOOT": dirs[arm]} if dirs[arm] else {})}
            m = Manager(out, f"rss_{arm}_r{rep + 1}", **env)
            try:
                st, info = http("POST", "/clone", {"pillar": "A"})
                row = {"rep": rep + 1, "arm": arm, "status": st}
                if st == 200:
                    row.update({k: info.get(k) for k in ["kpi2_ready_s", "kpi1_rss_mb_at_ready", "kpi1_rss_mb_peak"]},
                               smaps_ready=smaps(info["pid"]))
                    mem = dict(l.split(":") for l in guest(info["mgmt_ip"], "cat /proc/meminfo").splitlines() if ":" in l)
                    row["guest_mib"] = {k: round(int(mem[k].split()[0]) / 1024, 1) for k in
                                        ["MemTotal", "MemFree", "Cached", "Buffers", "AnonPages", "Slab"] if k in mem}
                    time.sleep(10)
                    row["smaps_10s"] = smaps(info["pid"])
                else:
                    row["detail"] = str(info)[:300]
                rows.append(row)
                print(json.dumps(row), flush=True)
            finally:
                m.stop()
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--parts", default="p1,p2,p3")
    ap.add_argument("--restore-dir", default="/work/lab/images/restore/exp2-v1")
    ap.add_argument("--golden", default="/work/lab/images/victim-no-honeydata.qcow2")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    sh("ovs-vsctl --may-exist add-br s1")
    result = {"started": time.time()}
    for part in args.parts.split(","):
        if part == "p1":
            result["p1"] = p1(args.out, "A_original", "") + p1(args.out, "C_full", "full")
        elif part == "p2":
            result["p2"] = p2(args.out)
        elif part == "p3":
            result["p3"] = p3(args.out)
        elif part == "p2b":
            result["p2b"] = p2b(args.out)
        elif part == "p4hd":
            result["p4hd"] = p4hd(args.out)
        elif part == "p4":
            result["p4"] = p4(args.out, args.restore_dir, args.golden)
        elif part == "p4id":
            result["p4id"] = p4id(args.out)
        elif part == "rss":
            result["rss"] = rss(args.out)
        print(part, json.dumps(result[part], default=str)[:3000], flush=True)
        json.dump(result, open(f"{args.out}/pilot.json", "w"), indent=1, default=str)
    result["finished"] = time.time()
    json.dump(result, open(f"{args.out}/pilot.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
