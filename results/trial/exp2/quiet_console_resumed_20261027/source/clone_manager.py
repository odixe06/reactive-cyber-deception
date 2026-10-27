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
CLONE_PORTS = list(range(20, 30))
VM_MEM_MB = int(os.environ.get("RCD_VM_MEM_MB", "2048"))   # authors' KVM code: 2048 MiB, 1 vCPU
HONEYDATA_URL = os.environ.get("RCD_HONEYDATA_URL", "http://honeydata:8000")
app = FastAPI()
lock = threading.Lock()
instances: dict[str, dict] = {}


def sh(cmd: str) -> str:
    return subprocess.run(cmd, shell=True, check=True, capture_output=True, text=True).stdout


def ensure_mgmt_bridge() -> None:
    if subprocess.run("ip link show mgmt0", shell=True, capture_output=True).returncode:
        sh("ip link add mgmt0 type bridge && ip addr add 10.99.0.254/24 dev mgmt0 && ip link set mgmt0 up")


def tcp_open(ip: str, port: int) -> bool:
    try:
        with socket.create_connection((ip, port), timeout=0.2):
            return True
    except OSError:
        return False


def honeydata_iso(name: str, files: dict[str, str]) -> Path:
    d = RUNTIME / f"{name}-hd"
    (d / "files").mkdir(parents=True, exist_ok=True)
    for fname, text in files.items():
        (d / "files" / Path(fname).name).write_text(text)
    (d / "MANIFEST").write_text("\n".join(sorted(files)) + "\n")
    iso = RUNTIME / f"{name}-hd.iso"
    sh(f"genisoimage -quiet -V HONEYDATA -r -J -o {iso} {d}")
    return iso


def boot(name: str, asset: str, port: int, idx: int, files: dict[str, str] | None, t0: float | None = None) -> dict:
    """Overlay + QEMU + taps + readiness probe; returns timings and resource figures.
    t0: time the clone was requested (KPI#2 includes honeydata generation when it precedes boot)."""
    RUNTIME.mkdir(parents=True, exist_ok=True)
    ensure_mgmt_bridge()
    t0 = t0 or time.time()
    overlay = RUNTIME / f"{name}.qcow2"
    overlay.unlink(missing_ok=True)
    sh(f"qemu-img create -q -f qcow2 -b {GOLDEN[asset]} -F qcow2 {overlay}")
    t_overlay = time.time()  # overlay_s below also contains honeydata generation if t0 preceded it
    iso = honeydata_iso(name, files) if files else None
    t_honeydata = time.time()
    tap, mtap, mgmt_ip = f"vm{idx}d", f"vm{idx}m", f"10.99.0.{idx}"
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
       f"-drive file={overlay},if=virtio,format=qcow2 {hd} "
       f"-netdev tap,id=d0,ifname={tap},script=no,downscript=no -device virtio-net-pci,netdev=d0,mac={VICTIM_MAC} "
       f"-netdev tap,id=m0,ifname={mtap},script=no,downscript=no "
       f"-device virtio-net-pci,netdev=m0,mac=52:54:00:99:00:{idx:02x}")
    sh(f"ethtool -K {tap} tx off tso off gso off gro off >/dev/null 2>&1 || true; ip link set {tap} up && "
       f"ovs-vsctl add-port s1 {tap} -- set interface {tap} ofport_request={port} && "
       f"ip link set {mtap} master mgmt0 up")
    t_started = time.time()
    proc = psutil.Process(int(pidfile.read_text()))
    peak_rss, cpu_samples = 0, []
    psutil.cpu_percent()
    while not (tcp_open(mgmt_ip, 11111) and tcp_open(mgmt_ip, 22)):
        if time.time() - t_started > 180:
            raise HTTPException(504, f"{name} not ready after 180 s")
        peak_rss = max(peak_rss, proc.memory_info().rss)
        cpu_samples.append(psutil.cpu_percent())
        time.sleep(0.05)
    t_ready = time.time()
    info = {"name": name, "asset": asset, "port": port, "mgmt_ip": mgmt_ip, "pid": proc.pid,
            "direct_boot": direct_boot,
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


@app.post("/instances/victim")
def start_victim():
    with lock:
        if "victim" in instances:
            return instances["victim"]
        return boot("victim", "victim1", 1, 1, None)


@app.post("/clone")
def clone(req: CloneReq):
    t_req = time.time()
    with lock:
        used = {i["port"] for i in instances.values()}
        free = [p for p in CLONE_PORTS if p not in used]
        if not free:
            raise HTTPException(503, "no free clone port")
        port = free[0]
        name = f"clone{port}"
    files, hd = (req.files, {}) if req.files or not req.honeydata else fetch_honeydata(req.asset)
    info = boot(name, req.asset, port, port, files, t0=t_req)
    info.update(pillar=req.pillar, honeydata=hd)
    return info


def fetch_honeydata(asset: str) -> tuple[dict[str, str], dict]:
    """Ask the fake-data service for honeydata versions of the asset's sensitive files."""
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
