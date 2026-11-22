#!/usr/bin/env python3
"""Stable-frontend run with a content-reading H2 client. RCD_HONEY_BLOB=1 overlays blob.bin inside the honey's mount
namespace at setup, so a restored server reads honey content by the same path and the handover does no extra work."""
import hashlib
import json
import os
import random
import subprocess
import sys

sys.path.insert(0, os.path.dirname(__file__))
import exp1_tls_proxy as proxy
from exp1_tls import KEYS, start_services

HONEY_BLOB = "/dev/shm/rcd-honey-blob.bin"
REAL_BLOB = f"{KEYS}/blob.bin"
OVERLAY = os.environ.get("RCD_HONEY_BLOB") == "1"
HONEY_OF = {"h1": "h2", "vlegit": "hlegit"}  # victim host -> honey host receiving that tree (vlegit: trial A)


def sha256(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def start_with_overlay(h, proto, service_ip="10.0.0.1"):
    if OVERLAY:
        with open(HONEY_BLOB, "wb") as fh:
            fh.write(random.Random(20261106).randbytes(os.path.getsize(REAL_BLOB)))
        honey = subprocess.check_output(["pgrep", "-f", f"mininet:{HONEY_OF[h.name]}$"], text=True).split()[0]
        subprocess.run(["nsenter", "-t", honey, "-m", "mount", "--bind", HONEY_BLOB, REAL_BLOB], check=True)
    return start_services(h, proto, service_ip)


def content_workload(a, proto, out, seconds):
    if proto != "h2":
        sys.exit("content workload is HTTP/2 only")
    with open(f"{out}/content_hashes.json", "w") as fh:
        json.dump({"real": sha256(REAL_BLOB), "honey": sha256(HONEY_BLOB) if OVERLAY else None}, fh)
    return a.popen(["bash", "-c", f"timeout {seconds + 15} python3 /work/experiments/exp1_spe/h2_content_client.py "
                    f"--streams {os.environ.get('RCD_H2_STREAMS', '16')} --seconds {seconds - 2} --out {out}/content.csv "
                    f"> {out}/client.log 2>&1"])


proxy.start_services = start_with_overlay
proxy.workload = content_workload

if __name__ == "__main__":
    proxy.main()
