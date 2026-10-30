#!/usr/bin/env python3
"""P4 (2026-10-30, outside the paper): save a booted, service-ready clone as RAM state + disk for restore.

    docker exec -e RCD_GOLDEN_IMAGE=/work/lab/images/victim-no-honeydata.qcow2 rcd-lab \
        python3 /work/lab/build_restore_state.py --out /var/lib/rcd-restore/exp2-v1

Boots through clone_manager.boot() (same QEMU arguments as a clone, 2048 MiB/1 vCPU) with a QMP
socket, lets services settle, live-migrates its RAM to state.bin, keeps the overlay as
disk.qcow2. Clones started with RCD_CLONE_RESTORE=<out> resume this state on a fresh CoW overlay.
"""
import argparse
import hashlib
import json
import os
import shutil
import socket
import subprocess
import time
from pathlib import Path

os.environ["RCD_VM_QMP"] = "1"
import clone_manager as cm  # noqa: E402

IDX = 99


def qmp(path):
    s = socket.socket(socket.AF_UNIX)
    s.connect(path)
    f = s.makefile("rw")
    json.loads(f.readline())

    def call(cmd, **args):
        f.write(json.dumps({"execute": cmd, **({"arguments": args} if args else {})}) + "\n")
        f.flush()
        while True:
            msg = json.loads(f.readline())
            if "return" in msg or "error" in msg:
                return msg
    call("qmp_capabilities")
    return call


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--settle", type=float, default=10.0)
    ap.add_argument("--wipe", action="store_true",
                    help="boot with an empty-manifest ISO so the saved state holds no real /srv/corp file")
    a = ap.parse_args()
    out = Path(a.out)
    assert not out.exists(), f"refuse to overwrite {out}"
    out.mkdir(parents=True)
    subprocess.run("ovs-vsctl --may-exist add-br s1", shell=True, check=True)
    cm.ARTIFACT_GATE = a.wipe  # wipe ISO path of honeydata_iso; restored clones replay the same drive
    info = cm.boot("restoresrc", "victim1", IDX, IDX, {} if a.wipe else None)
    corp = subprocess.run(["ssh", "-i", cm.ATTEST_KEY, "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null",
                           "-o", "BatchMode=yes", f"corp@10.99.0.{IDX}", "ls /srv/corp | wc -l"],
                          capture_output=True, text=True).stdout.strip()
    time.sleep(a.settle)
    call = qmp(str(cm.RUNTIME / "restoresrc.qmp"))
    # No "stop" first: a paused source carries runstate=paused in the stream and the clone would
    # resume paused (exp2-v1, 2026-10-30). Live migration pauses the source itself at completion.
    assert "return" in call("migrate", uri=f"exec:cat > {out / 'state.bin'}")
    while (st := call("query-migrate")["return"].get("status")) not in ("completed", "failed"):
        time.sleep(0.2)
    assert st == "completed", st
    call("quit")
    time.sleep(1)
    shutil.copyfile(cm.RUNTIME / "restoresrc.qcow2", out / "disk.qcow2")
    subprocess.run(f"ovs-vsctl --if-exists del-port s1 vm{IDX}d; ip link del vm{IDX}m", shell=True)
    meta = {"mgmt_idx": IDX, "iso_drive": a.wipe, "srv_corp_files_at_save": corp, "golden": str(cm.GOLDEN["victim1"]), "settle_s": a.settle, "created": time.time(),
            "source_boot": info, "vm_mem_mb": cm.VM_MEM_MB,
            "sha256": {f: hashlib.sha256((out / f).read_bytes()).hexdigest() for f in ["state.bin", "disk.qcow2"]}}
    (out / "meta.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps({k: meta[k] for k in ["mgmt_idx", "sha256"]}), "state bytes", (out / "state.bin").stat().st_size)


if __name__ == "__main__":
    main()
