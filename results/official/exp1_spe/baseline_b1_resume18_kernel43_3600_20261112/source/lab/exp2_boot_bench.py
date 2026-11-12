#!/usr/bin/env python3
"""Boot-only Exp2 diagnosis; no attacker/redirection, never an official Exp2 run."""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(__file__))
import clone_manager as cm


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--golden", type=Path, default=cm.GOLDEN["victim1"])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--reps", type=int, default=3)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    cm.GOLDEN["victim1"] = args.golden
    subprocess.run(["ovs-vsctl", "--may-exist", "add-br", "s1"], check=True)
    for rep in range(1, args.reps + 1):
        prefix = args.out / f"boot_r{rep}"
        if prefix.with_suffix(".json").exists():
            continue
        name = f"boottrial{rep}"
        try:
            info = cm.boot(name, "victim1", 20, 20, None)
            info.update(golden=str(args.golden), boot_only=True, official=False)
            prefix.with_suffix(".json").write_text(json.dumps(info, indent=2))
            cmd = ["ssh", "-i", "/work/results/keys/client_key", "-o", "BatchMode=yes",
                   "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null",
                   "-o", "ConnectTimeout=5", f"corp@{info['mgmt_ip']}"]
            diagnostic = ("systemd-analyze time; systemd-analyze critical-chain rcd-echo.service ssh.service; "
                          "systemd-analyze blame; systemctl show rcd-honeydata.service rcd-echo.service "
                          "ssh.service systemd-networkd-wait-online.service "
                          "-p Id -p ActiveEnterTimestampMonotonic -p ExecMainStartTimestampMonotonic "
                          "-p ExecMainExitTimestampMonotonic; cat /proc/cmdline; "
                          "sudo -n true && echo ROOT_SUDO_AVAILABLE")
            r = subprocess.run(cmd + [diagnostic], capture_output=True, text=True, timeout=30)
            prefix.with_suffix(".diagnostic.txt").write_text(r.stdout + r.stderr)
            console = cm.RUNTIME / f"{name}.console.log"
            if console.exists():
                prefix.with_suffix(".console.log").write_bytes(console.read_bytes())
            print(f"rep={rep} ready={info['kpi2_ready_s']} boot={info['boot_s']}", flush=True)
        finally:
            cm.stop_all()
            time.sleep(1)
    subprocess.run(["ovs-vsctl", "--if-exists", "del-br", "s1"], check=True)


if __name__ == "__main__":
    main()
