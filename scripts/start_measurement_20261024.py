"""Start the approved local measurement service; NTP is restored when it exits."""
import argparse
import os
import pwd
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("stage", choices=["clock", "rerun", "campaign"])
stage = parser.parse_args().stage
(root / "results/logs").mkdir(parents=True, exist_ok=True)
prefix = ["docker", "run", "--rm", "--privileged", "--pid=host", "--entrypoint", "nsenter",
          "rcd/lab:dev", "-t", "1", "-m", "-p", "--"]
python = Path(sys.executable).resolve()
user = pwd.getpwuid(os.getuid()).pw_name
command = ["systemd-run", f"--unit=rcd-network-{stage}-20261024", f"--uid={user}",
           f"--working-directory={root}",
           f"--setenv=PATH={python.parent}:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
           "--property=ExecStartPre=+/usr/bin/systemctl stop systemd-timesyncd",
           "--property=ExecStopPost=+/usr/bin/systemctl start systemd-timesyncd",
           f"--property=StandardOutput=append:{root}/results/logs/{stage}_session_20261024.log",
           "--property=StandardError=inherit", str(python), "-u",
           str(root / "scripts/measurement_session_20261024.py"), stage]
subprocess.run(prefix + command, check=True)
