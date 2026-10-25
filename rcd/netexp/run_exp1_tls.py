"""Run Exp1 §4.2.3 (encrypted / adaptive-window protocols) with a fresh controller and IDS per run.

    python -m rcd.netexp.run_exp1_tls --protos ssh h2 mqtt --reps 3 --seconds 60
    python -m rcd.netexp.analyze_exp1_tls
    # control runs (alert logged, no redirect; trial): --config exp1_tls_ctrl.yaml --out results/trial/exp1_tls/ctrl_pre_clockfix
    # live migration of a VM instead of CRIU (trial): --script exp1_tls_vm.py --out results/trial/exp1_tls/vm_pre_clockfix
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path

from .run_exp1 import ROOT, HostMonitor, fresh_run_dir, sh, start_stack


def run_one(proto: str, rep: int, seconds: int, out_root: Path, config: str = "exp1_tls.yaml",
            script: str = "exp1_tls.py", h2_streams: int = 1, duplex_rate: bool = False,
            mqtt_compat: bool = False, fq_pacing: bool = False) -> Path:
    run = out_root.resolve() / f"{proto}_r{rep}"
    if not fresh_run_dir(run):
        return run
    env = {"RUN_DIR": f"./{run.relative_to(ROOT)}", "RCD_CONFIG": config}
    if not start_stack(run, env):
        return run
    mon = HostMonitor(run / "host_samples.csv")
    mon.start()
    r = sh(f"docker exec -e RCD_H2_STREAMS={h2_streams} -e RCD_DUPLEX_RATE={int(duplex_rate)} "
           f"-e RCD_MQTT_CRIU_COMPAT={int(mqtt_compat)} "
           f"-e RCD_FRONT_FQ={int(fq_pacing)} "
           f"rcd-lab python3 /work/lab/{script} --proto {proto} --seconds {seconds} "
           f"--out /work/{run.relative_to(ROOT)}", env, check=False, timeout=1200)
    mon.stop.set()
    (run / "lab_stdout.txt").write_text(r.stdout + r.stderr)
    sh("docker compose stop controller ids", env, check=False)
    sh(f"docker exec rcd-lab chown -R {os.getuid()}:{os.getgid()} /work/{run.relative_to(ROOT)}", check=False)
    print(f"{run.name}: exit={r.returncode}", flush=True)
    return run


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--protos", nargs="+", default=["ssh", "h2", "mqtt"])
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--seconds", type=int, default=60)
    ap.add_argument("--out", type=Path, default=ROOT / "results/official/exp1_tls")
    ap.add_argument("--config", default="exp1_tls.yaml", help="controller config in controller/config/")
    ap.add_argument("--script", default="exp1_tls.py", help="lab script in lab/")
    ap.add_argument("--h2-streams", type=int, default=1, help="concurrent HTTP/2 streams; trial option")
    ap.add_argument("--duplex-rate", action="store_true", help="also shape traffic towards attacker; trial option")
    ap.add_argument("--mqtt-criu-compat", action="store_true", help="trial: dedicated lab broker outside host path-attached AppArmor profile")
    ap.add_argument("--fq-pacing", action="store_true", help="trial: fq maxrate on stable frontend public egress")
    a = ap.parse_args()
    for rep in range(1, a.reps + 1):
        for proto in a.protos:
            run_one(proto, rep, a.seconds, a.out, a.config, a.script, a.h2_streams, a.duplex_rate,
                    a.mqtt_criu_compat, a.fq_pacing)


if __name__ == "__main__":
    main()
