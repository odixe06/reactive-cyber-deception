#!/usr/bin/env python3
"""Deceptive clone generator, system-clone part (paper §3.3, "victim machine image").

Runs inside rcd-lab next to OVS. A clone is a copy-on-write qcow2 overlay of the golden image,
booted with QEMU-KVM with the victim's MAC on the data NIC (OVS port from a pool) and a
management NIC on bridge mgmt0 used only for the readiness probe (KPI#2). Optional honeydata is
attached as an ISO labelled HONEYDATA that replaces the sensitive files before services start.

    uvicorn clone_manager:app --host 0.0.0.0 --port 8081   (cwd /work/lab)
API:
    POST   /instances/victim                     boot the real asset (OVS port 1)
    POST   /clone {asset, honeydata, pillar, files?: {name: text}}
    GET    /instances
    DELETE /instances/{name}
"""
from __future__ import annotations

import hashlib
import json
import os
import shlex
import socket
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

import psutil
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

IMAGES = Path(os.environ.get("RCD_IMAGES", "/work/lab/images"))
RUNTIME = Path(os.environ.get("RCD_VM_RUNTIME", "/var/lib/rcd-vms"))
GOLDEN = {"victim1": Path(os.environ.get("RCD_GOLDEN_IMAGE", str(IMAGES / "victim-golden.qcow2")))}
VICTIM_MAC = "00:00:00:00:00:01"
# Exp2 official (2026-11-16): RCD_CLONE_PORTS=2 puts the clone on the authors' honey port.
CLONE_PORTS = [int(p) for p in os.environ.get("RCD_CLONE_PORTS", ",".join(map(str, range(20, 30)))).split(",")]
VM_MEM_MB = int(os.environ.get("RCD_VM_MEM_MB", "2048"))   # authors' KVM code: 2048 MiB, 1 vCPU
HONEYDATA_URL = os.environ.get("RCD_HONEYDATA_URL", "http://honeydata:8000")
# P1 (2026-10-30, outside the paper, off by default): "" = original manager; "reserve" = port/name
# reserved inside the lock until boot ends + cleanup of a failed boot; "full" = reserve + budget
# (active + reserved clones <= RCD_CLONE_BUDGET, structured 503) + idempotency by op_id.
ADMISSION = os.environ.get("RCD_CLONE_ADMISSION", "")
# P2 (2026-10-30, outside the paper, off by default): honeydata must pass rcd.honeydata.gate at the
# ISO sink; any rejected file fails the clone closed (422) and the files go to quarantine.
ARTIFACT_GATE = os.environ.get("RCD_ARTIFACT_GATE") == "1"
# With the gate, a C/I clone also gets a sink check (2026-10-30, after Exp2 guarded showed hd_leak=1.0):
# no honeydata -> empty-manifest ISO so the guest wipes /srv/corp; after readiness /srv/corp is hashed
# over mgmt SSH and must equal the approved set, otherwise the clone is destroyed (422).
ATTEST_KEY = os.environ.get("RCD_ATTEST_KEY", "/work/results/keys/client_key")
# P3 (2026-10-30, outside the paper, off by default): guests on mgmt0 may only answer connections the
# host opened (readiness probe); no guest-initiated traffic to host services, other guests or beyond.
MGMT_POLICY = os.environ.get("RCD_MGMT_POLICY") == "1"
# P4 (2026-10-30, outside the paper, off by default; paper option (c) "suspended machine"): clones resume a
# RAM+disk state saved by lab/build_restore_state.py instead of cold booting. Clones only, never the victim.
# The saved virtio-net state carries the source's mgmt MAC/IP, so one restored clone at a time.
RESTORE = os.environ.get("RCD_CLONE_RESTORE")
# P4 per-clone identity (trial 2026-10-30): a restored clone answers on mgmt 10.99.0.<port> with its own
# MAC and a reseeded RNG, from an RCDID disk hot-plugged right after resume (image with RCD_IDWATCH=1).
RESTORE_IDENTITY = os.environ.get("RCD_RESTORE_IDENTITY") == "1"
# P4d honeydata pool (trial 2026-10-30): honeydata does not depend on the attack, so sets generated before the
# alert wait in <dir>/<set>/; a C/I clone takes one (used once, renamed used-*) instead of calling the LLM.
# The artifact gate still approves the set when the ISO is built.
HONEYDATA_POOL = os.environ.get("RCD_HONEYDATA_POOL")
# Rules for both iptables and ip6tables (rcd-lab ships iptables-nft, not nft). Inserted in reverse
# so the final order is: answers to host-opened connections accepted, every other packet dropped.
MGMT_RULES = ["INPUT -i mgmt0 -j DROP",
              "INPUT -i mgmt0 -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT",
              "FORWARD -i mgmt0 -j DROP", "FORWARD -o mgmt0 -j DROP"]
BUDGET = int(os.environ.get("RCD_CLONE_BUDGET", str(len(CLONE_PORTS))))
app = FastAPI()
lock = threading.Lock()
instances: dict[str, dict] = {}
reserved: dict[int, str] = {}   # clone port -> op id, while honeydata/boot is in flight
ops: dict[str, dict] = {}       # op id -> {body, done, result | error}


def sh(cmd: str) -> str:
    return subprocess.run(cmd, shell=True, check=True, capture_output=True, text=True).stdout


def ensure_mgmt_bridge() -> None:
    if subprocess.run("ip link show mgmt0", shell=True, capture_output=True).returncode:
        sh("ip link add mgmt0 type bridge && ip addr add 10.99.0.254/24 dev mgmt0 && ip link set mgmt0 up")
    if MGMT_POLICY:
        for tool in ("iptables", "ip6tables"):
            for rule in MGMT_RULES:
                if subprocess.run(f"{tool} -C {rule}", shell=True, capture_output=True).returncode:
                    sh(f"{tool} -I {rule}")


def mgmt_port_cmd(mtap: str) -> str:
    """Attach a guest management tap; with P3 the port is isolated (no guest-to-guest frames)."""
    return f"ip link set {mtap} master mgmt0 up" + (f" && bridge link set dev {mtap} isolated on" if MGMT_POLICY else "")


def tcp_open(ip: str, port: int) -> bool:
    try:
        with socket.create_connection((ip, port), timeout=0.2):
            return True
    except OSError:
        return False


def honeydata_iso(name: str, files: dict[str, str], asset: str = "victim1", label: str = "HONEYDATA") -> Path:
    d = RUNTIME / f"{name}-hd"
    if ARTIFACT_GATE and not files:  # wipe-only ISO: nothing to approve, guest empties /srv/corp
        decision = {"asset": asset, "approved": True, "files": [], "rejected": {}, "wipe": True}
    elif ARTIFACT_GATE:
        from rcd.honeydata.gate import approve
        decision = approve(asset, files, json.loads((IMAGES / "assets" / f"{asset}.json").read_text())["docs"])
        (RUNTIME / f"{name}-gate.json").write_text(json.dumps(decision, indent=1))
        if not decision["approved"]:
            q = RUNTIME / "quarantine" / f"{name}-{int(time.time() * 1000)}"
            q.mkdir(parents=True, exist_ok=True)
            for i, text in enumerate(files.values()):
                (q / f"{i:03d}.txt").write_text(text)
            (q / "decision.json").write_text(json.dumps(decision, indent=1))
            raise HTTPException(422, {"error": "artifact_gate_rejected", "rejected": decision["rejected"]})
    (d / "files").mkdir(parents=True, exist_ok=True)
    for fname, text in files.items():
        (d / "files" / Path(fname).name).write_text(text)
    if ARTIFACT_GATE:  # bytes on disk must still be the approved bytes right before the ISO is built
        from rcd.honeydata.gate import verify
        changed = verify({p.name: p.read_text() for p in (d / "files").iterdir()}, decision)
        if changed:
            raise HTTPException(422, {"error": "artifact_changed_after_approval", "files": changed})
    (d / "MANIFEST").write_text("\n".join(sorted(files)) + "\n")
    iso = RUNTIME / f"{name}-hd.iso"
    sh(f"genisoimage -quiet -V {label} -r -J -o {iso} {d}")
    return iso


def identity_iso(name: str, idx: int) -> Path:
    d = RUNTIME / f"{name}-id"
    d.mkdir(parents=True, exist_ok=True)
    (d / "mgmt").write_text(f"52:54:00:99:00:{idx:02x} 10.99.0.{idx}\n")
    (d / "seed").write_bytes(os.urandom(64))
    iso = RUNTIME / f"{name}-id.iso"
    sh(f"genisoimage -quiet -V RCDID -r -J -o {iso} {d}")
    return iso


def qemu_alive(proc: psutil.Process) -> bool:
    try:
        return proc.is_running() and proc.status() != psutil.STATUS_ZOMBIE
    except psutil.NoSuchProcess:
        return False


def guest_clock(mgmt_ip: str) -> float:
    out = subprocess.run(["ssh", "-i", ATTEST_KEY, "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null",
                          "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", f"corp@{mgmt_ip}", "date +%s.%N"],
                         capture_output=True, text=True, timeout=20)
    return float(out.stdout.strip() or 0)


def wait_dead(proc: psutil.Process, seconds: float) -> bool:
    end = time.time() + seconds
    while time.time() < end:
        if not qemu_alive(proc):
            return True
        time.sleep(0.05)
    return False


def boot(name: str, asset: str, port: int, idx: int, files: dict[str, str] | None, t0: float | None = None) -> dict:
    """Overlay + QEMU + taps + readiness probe; returns timings and resource figures.
    t0: time the clone was requested (KPI#2 includes honeydata generation when it precedes boot)."""
    RUNTIME.mkdir(parents=True, exist_ok=True)
    ensure_mgmt_bridge()
    t0 = t0 or time.time()
    overlay = RUNTIME / f"{name}.qcow2"
    overlay.unlink(missing_ok=True)
    restore = json.loads((Path(RESTORE) / "meta.json").read_text()) if RESTORE and name != "victim" else None
    backing = Path(RESTORE) / "disk.qcow2" if restore else GOLDEN[asset]
    sh(f"qemu-img create -q -f qcow2 -b {backing} -F qcow2 {overlay}")
    t_overlay = time.time()  # overlay_s below also contains honeydata generation if t0 preceded it
    hot_iso = None
    if restore:  # same drives as the snapshot source; honeydata goes on a disk hot-plugged after resume
        iso = honeydata_iso(f"{name}-base", {}, asset) if restore.get("iso_drive") else None
        hot_iso = honeydata_iso(f"{name}-hot", files, asset, "HONEYDATA2") if files else None
    else:
        iso = honeydata_iso(name, files, asset) if files or (ARTIFACT_GATE and files == {}) else None
    t_honeydata = time.time()
    tap, mtap = f"vm{idx}d", f"vm{idx}m"
    mgmt_idx = restore["mgmt_idx"] if restore else idx  # QEMU NIC MAC must match the saved device
    mgmt_ip = f"10.99.0.{idx if restore and RESTORE_IDENTITY else mgmt_idx}"
    pidfile = RUNTIME / f"{name}.pid"
    hd = f"-drive file={iso},if=virtio,format=raw,readonly=on" if iso else ""
    direct_boot = os.environ.get("RCD_VM_DIRECT_BOOT")
    kernel_args = ""
    if direct_boot:
        boot_dir = Path(direct_boot)
        kernel_args = (f"-kernel {shlex.quote(str(boot_dir / 'vmlinuz'))} "
                       f"-initrd {shlex.quote(str(boot_dir / 'initrd.img'))} "
                       f"-append {shlex.quote((boot_dir / 'cmdline').read_text().strip())} ")
    sh(f"qemu-system-x86_64 -enable-kvm -cpu host -m {VM_MEM_MB} -smp 1 -display none -daemonize "
       f"{kernel_args}"
       f"-pidfile {pidfile} -serial file:{RUNTIME}/{name}.console.log "
       + (f"-incoming {shlex.quote('exec:cat ' + str(Path(RESTORE) / 'state.bin'))} " if restore else "")
       + (f"-qmp unix:{RUNTIME}/{name}.qmp,server=on,wait=off " if restore or os.environ.get("RCD_VM_QMP") else "") +
       f"-drive file={overlay},if=virtio,format=qcow2 {hd} "
       f"-netdev tap,id=d0,ifname={tap},script=no,downscript=no -device virtio-net-pci,netdev=d0,mac={VICTIM_MAC} "
       f"-netdev tap,id=m0,ifname={mtap},script=no,downscript=no "
       f"-device virtio-net-pci,netdev=m0,mac=52:54:00:99:00:{mgmt_idx:02x}")
    sh(f"ethtool -K {tap} tx off tso off gso off gro off >/dev/null 2>&1 || true; ip link set {tap} up && "
       f"ovs-vsctl add-port s1 {tap} -- set interface {tap} ofport_request={port} && "
       f"{mgmt_port_cmd(mtap)}")
    t_started = time.time()
    proc = psutil.Process(int(pidfile.read_text()))
    if restore and RESTORE_IDENTITY:  # hot-plug once the incoming state runs; the probe waits for the new IP
        id_iso = identity_iso(name, idx)
        while qmp(RUNTIME / f"{name}.qmp", [("query-status", {})])["status"] != "running":
            if time.time() - t_started > 30:
                raise HTTPException(504, f"{name}: restore did not resume")
            time.sleep(0.02)
        qmp(RUNTIME / f"{name}.qmp", [
            ("blockdev-add", {"driver": "raw", "node-name": "rcdid", "read-only": True,
                              "file": {"driver": "file", "filename": str(id_iso)}}),
            ("device_add", {"driver": "virtio-blk-pci", "drive": "rcdid", "id": "rcdiddev"})])
    peak_rss, cpu_samples = 0, []
    psutil.cpu_percent()
    while not (tcp_open(mgmt_ip, 11111) and tcp_open(mgmt_ip, 22)):
        if time.time() - t_started > 180:
            raise HTTPException(504, f"{name} not ready after 180 s")
        if ADMISSION and not qemu_alive(proc):
            try:
                seen = {"pid": proc.pid, "status": proc.status(), "cmd": " ".join(proc.cmdline())[:120]}
            except psutil.Error as e:
                seen = {"pid": proc.pid, "error": repr(e)}
            raise HTTPException(502, f"{name}: QEMU exited during readiness {seen}")  # P1 fail-fast
        peak_rss = max(peak_rss, proc.memory_info().rss)
        cpu_samples.append(psutil.cpu_percent())
        time.sleep(0.05)
    clock_sync_s = None
    if restore:  # a resumed guest keeps the snapshot's clock until rcd-rtcsync steps it: not ready before
        t_sync = time.time()
        while abs(guest_clock(mgmt_ip) - time.time()) > 1.0:
            if time.time() - t_sync > 15:
                raise HTTPException(504, f"{name}: guest clock not synced after restore")
            time.sleep(0.1)
        clock_sync_s = round(time.time() - t_sync, 3)
        if hot_iso:
            qmp(RUNTIME / f"{name}.qmp", [
                ("blockdev-add", {"driver": "raw", "node-name": "hot", "read-only": True,
                                  "file": {"driver": "file", "filename": str(hot_iso)}}),
                ("device_add", {"driver": "virtio-blk-pci", "drive": "hot", "id": "hotdev"})])
    t_ready = time.time()
    info = {"name": name, "asset": asset, "port": port, "mgmt_ip": mgmt_ip, "pid": proc.pid,
            "direct_boot": direct_boot, "restored_from": RESTORE if restore else None, "clock_sync_s": clock_sync_s,
            "restore_identity": bool(restore and RESTORE_IDENTITY),
            "honeydata_files": len(files or {}),
            "t_request": t0, "t_ready": t_ready,
            "kpi2_ready_s": round(t_ready - t0, 3),
            "overlay_s": round(t_overlay - t0, 3), "honeydata_iso_s": round(t_honeydata - t_overlay, 3),
            "boot_s": round(t_ready - t_started, 3),
            "kpi1_rss_mb_at_ready": round(proc.memory_info().rss / 2**20, 1),
            "kpi1_rss_mb_peak": round(max(peak_rss, proc.memory_info().rss) / 2**20, 1),
            "kpi1_overlay_mb": round(overlay.stat().st_size / 2**20, 2),
            "kpi1_host_cpu_pct_mean_boot": round(sum(cpu_samples) / len(cpu_samples), 1) if cpu_samples else None,
            "tap": tap, "mgmt_tap": mtap}
    instances[name] = info
    return info


class CloneReq(BaseModel):
    asset: str = "victim1"
    honeydata: bool = False
    pillar: str = "C"
    files: dict[str, str] | None = None
    op_id: str | None = None   # idempotency key, used only when RCD_CLONE_ADMISSION=full


@app.post("/instances/victim")
def start_victim():
    with lock:
        if "victim" in instances:
            return instances["victim"]
        return boot("victim", "victim1", 1, 1, None)


@app.post("/clone")
def clone(req: CloneReq):
    t_req = time.time()
    if ADMISSION:
        return admitted_clone(req, t_req)
    with lock:
        used = {i["port"] for i in instances.values()}
        free = [p for p in CLONE_PORTS if p not in used]
        if not free:
            raise HTTPException(503, "no free clone port")
        port = free[0]
        name = f"clone{port}"
    files, hd = (req.files, {}) if req.files or not req.honeydata else fetch_honeydata(req.asset)
    files = sink_files(req, files)
    info = boot(name, req.asset, port, port, files, t0=t_req)
    info.update(pillar=req.pillar, honeydata=hd)
    try:
        attest(req, info, files)
    except HTTPException:
        cleanup(name, port)
        raise
    return info


def sink_files(req: CloneReq, files: dict[str, str] | None) -> dict[str, str] | None:
    """With the gate, a C/I clone never keeps the image's real files: no honeydata means wipe ({})."""
    return {} if ARTIFACT_GATE and req.pillar in ("C", "I") and not files else files


def qmp(path: Path, commands: list[tuple[str, dict]]):
    """Runs the commands in order; returns the last command's result."""
    s = socket.socket(socket.AF_UNIX)
    s.connect(str(path))
    f = s.makefile("rw")
    f.readline()
    for cmd, args in [("qmp_capabilities", {})] + commands:
        f.write(json.dumps({"execute": cmd, **({"arguments": args} if args else {})}) + "\n")
        f.flush()
        while True:
            msg = json.loads(f.readline())
            if "error" in msg:
                raise HTTPException(502, {"error": "qmp", "command": cmd, "detail": msg["error"]})
            if "return" in msg:
                break
    s.close()
    return msg["return"]


def attest(req: CloneReq, info: dict, files: dict[str, str] | None) -> None:
    """Hash /srv/corp inside the ready clone; it must hold exactly the approved files.
    A restored clone gets its honeydata from a hot-plugged disk, so it may take a few tries."""
    if not (ARTIFACT_GATE and req.pillar in ("C", "I")):
        return
    t = time.time()
    while True:
        out, found, expected = _attest_once(info, files)
        if (not out.returncode and found == expected) or not info.get("restored_from") or time.time() - t > 10:
            break
        time.sleep(0.2)
    info["attest_s"] = round(time.time() - t, 3)
    if out.returncode or found != expected:
        raise HTTPException(422, {"error": "attestation_failed", "ssh_rc": out.returncode,
                                  "unexpected": sorted(found.keys() - expected.keys())[:10],
                                  "missing": sorted(expected.keys() - found.keys())[:10],
                                  "changed": sorted(n for n in found.keys() & expected.keys() if found[n] != expected[n])})


def _attest_once(info: dict, files: dict[str, str] | None):
    out = subprocess.run(["ssh", "-i", ATTEST_KEY, "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null",
                          "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", f"corp@{info['mgmt_ip']}",
                          "cd /srv/corp && find . -maxdepth 1 -type f -exec sha256sum {} +"],
                         capture_output=True, text=True, timeout=30)
    found = {l.split()[1][2:]: l.split()[0] for l in out.stdout.splitlines() if len(l.split()) == 2}
    expected = {n: hashlib.sha256(x.encode()).hexdigest() for n, x in (files or {}).items()}
    return out, found, expected


def audit(event: str, **kw) -> None:
    RUNTIME.mkdir(parents=True, exist_ok=True)
    with (RUNTIME / "admission.jsonl").open("a") as fh:
        fh.write(json.dumps({"t": time.time(), "event": event, **kw}) + "\n")


def admitted_clone(req: CloneReq, t_req: float) -> dict:
    body = hashlib.sha256(req.model_dump_json(exclude={"op_id"}).encode()).hexdigest()
    op_id = req.op_id if ADMISSION == "full" and req.op_id else None
    with lock:
        op = ops.get(op_id) if op_id else None
        if op is not None and op["body"] != body:
            audit("idempotency_conflict", op_id=op_id)
            raise HTTPException(409, {"error": "op_id_conflict", "op_id": op_id})
        if op is None:
            active = sum(i["port"] in CLONE_PORTS for i in instances.values())
            if ADMISSION == "full" and active + len(reserved) >= BUDGET:
                audit("budget_reject", op_id=op_id, active=active, reserved=len(reserved), budget=BUDGET)
                raise HTTPException(503, {"error": "budget_exhausted", "active": active,
                                          "reserved": len(reserved), "budget": BUDGET})
            used = {i["port"] for i in instances.values()} | set(reserved)
            free = [p for p in CLONE_PORTS if p not in used]
            if not free:
                audit("port_reject", op_id=op_id)
                raise HTTPException(503, {"error": "no_free_clone_port"})
            port = free[0]
            reserved[port] = op_id or f"anon-{port}-{t_req}"
            audit("reserved", op_id=op_id, port=port)
            if op_id:
                ops[op_id] = {"body": body, "done": threading.Event()}
    if op is not None:  # same op already admitted: wait for its single boot, never start another
        audit("idempotent_replay", op_id=op_id)
        if not op["done"].wait(timeout=240):
            raise HTTPException(504, {"error": "op_in_flight", "op_id": op_id})
        if "error" in op:
            raise HTTPException(*op["error"])
        return op["result"]
    name = f"clone{port}"
    try:
        files, hd = (req.files, {}) if req.files or not req.honeydata else fetch_honeydata(req.asset)
        files = sink_files(req, files)
        info = boot(name, req.asset, port, port, files, t0=t_req)
        info.update(pillar=req.pillar, honeydata=hd, op_id=op_id)
        attest(req, info, files)
    except Exception as e:
        cleanup(name, port)
        status, detail = (e.status_code, e.detail) if isinstance(e, HTTPException) else (500, repr(e)[:300])
        audit("boot_failed", op_id=op_id, port=port, status=status, detail=str(detail))
        with lock:
            reserved.pop(port, None)
            if op_id:  # failed outcome is not cached: a retry with the same op_id starts afresh
                ops.pop(op_id)["done"].set()
        raise HTTPException(status, detail)
    with lock:
        reserved.pop(port, None)
        if op_id:
            ops[op_id]["result"] = info
            ops[op_id]["done"].set()
    audit("committed", op_id=op_id, port=port, kpi2_ready_s=info["kpi2_ready_s"])
    return info


def cleanup(name: str, port: int) -> None:
    """Release what a failed boot of `name` may have created: QEMU, OVS port, taps, overlay, ISO."""
    instances.pop(name, None)  # a failure after readiness (attestation) leaves no phantom instance
    pidfile = RUNTIME / f"{name}.pid"
    if pidfile.exists():  # the VM must be gone before the error returns: SIGTERM, then SIGKILL after 5 s
        try:
            proc = psutil.Process(int(pidfile.read_text().strip()))
            proc.terminate()
            if qemu_alive(proc) and not wait_dead(proc, 5):
                proc.kill()
        except (psutil.NoSuchProcess, ValueError):
            pass
        pidfile.unlink(missing_ok=True)
    subprocess.run(f"ovs-vsctl --if-exists del-port s1 vm{port}d; ip link del vm{port}d; ip link del vm{port}m",
                   shell=True, capture_output=True)
    (RUNTIME / f"{name}.qcow2").unlink(missing_ok=True)
    for stem in (name, f"{name}-base", f"{name}-hot"):
        (RUNTIME / f"{stem}-hd.iso").unlink(missing_ok=True)
        subprocess.run(f"rm -rf {RUNTIME / (stem + '-hd')}", shell=True)
    (RUNTIME / f"{name}-id.iso").unlink(missing_ok=True)
    subprocess.run(f"rm -rf {RUNTIME / (name + '-id')}", shell=True)


def fetch_honeydata(asset: str) -> tuple[dict[str, str], dict]:
    """Ask the fake-data service for honeydata versions of the asset's sensitive files."""
    sets = sorted(p for p in Path(HONEYDATA_POOL).iterdir() if p.is_dir() and not p.name.startswith("used-")) \
        if HONEYDATA_POOL else []
    if sets:
        used = sets[0].rename(sets[0].with_name("used-" + sets[0].name))
        files = {f.name: f.read_text() for f in sorted(used.iterdir())}
        return files, {"provider": "pool", "set": sets[0].name, "llm_s": 0.0, "n_files": len(files)}
    manifest = json.loads((IMAGES / "assets" / f"{asset}.json").read_text())
    body = json.dumps({"docs": manifest["docs"]}).encode()
    req = urllib.request.Request(HONEYDATA_URL + "/generate", data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        out = json.loads(r.read())
    if out["errors"]:
        raise HTTPException(502, f"honeydata failed for {sorted(out['errors'])}: {out['errors']}")
    return out["files"], {"provider": out["provider"], "llm_s": out["seconds"], "n_files": len(out["files"])}


@app.get("/instances")
def list_instances():
    for i in instances.values():
        try:
            i["rss_mb_now"] = round(psutil.Process(i["pid"]).memory_info().rss / 2**20, 1)
            i["overlay_mb_now"] = round((RUNTIME / f"{i['name']}.qcow2").stat().st_size / 2**20, 2)
        except (psutil.Error, OSError):
            i["rss_mb_now"] = None
    return instances


@app.delete("/instances/{name}")
def stop(name: str):
    i = instances.pop(name, None)
    if not i:
        raise HTTPException(404, name)
    subprocess.run(f"kill {i['pid']}; ovs-vsctl --if-exists del-port s1 {i['tap']}", shell=True)
    return {"stopped": name}


def stop_all() -> None:
    for name in list(instances):
        stop(name)
