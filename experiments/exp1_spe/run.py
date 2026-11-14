"""Run Exp1 §4.2.3 (encrypted / adaptive-window protocols) with a fresh controller and IDS per run.

    python -m experiments.exp1_spe.run --protos ssh h2 mqtt --reps 3 --seconds 60
    python -m rcd.netexp.analyze_exp1_tls
    # control runs (alert logged, no redirect; trial): --config experiments/exp1_spe/baseline/control.yaml --out results/trial/exp1_tls/ctrl_pre_clockfix
    # live migration of a VM instead of CRIU (trial): --script exp1_tls_vm.py --out results/trial/exp1_tls/vm_pre_clockfix
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from experiments.cpu_lock import verify_cpu_lock
from experiments.exp1.resources import verify_allocation, verify_startup
from rcd.netexp.run_exp1 import ROOT, HostMonitor, fresh_run_dir, sh, start_stack


COMPOSE_FILE = "compose.yaml:experiments/exp1/compose.common.yaml:experiments/compose.locked.yaml:experiments/exp1_spe/baseline/compose.yaml"
IDS_RULES = "/paper-exp1/baseline/snort.rules"  # same detector rule as Exp1
ORCHESTRATION_CPUS = set(range(8, 16))
CONTROLLER_CMD = ["ryu-manager", "--default-log-level", "30", "--ofp-tcp-listen-port", "6653", "rcd_controller.app"]
EXP1_MANIFEST = ROOT / "experiments/exp1/image_manifest.json"  # same images as Exp1, independent of deletable raw


def pin_orchestration() -> None:
    """Exp1 runs orchestration on CPU 8-15 (taskset); children inherit it."""
    os.sched_setaffinity(0, ORCHESTRATION_CPUS)


def run_one(proto: str, rep: int, seconds: int, out_root: Path, config: str = "experiments/exp1_spe/baseline/controller.yaml",
            script: str = "exp1_tls.py", h2_streams: int = 1, duplex_rate: bool = False,
            mqtt_compat: bool = False, fq_pacing: bool = False, h2_max_requests: int = 0, honey_blob: bool = False,
            a_mode: str = "") -> Path:
    run = out_root.resolve() / f"{proto}_r{rep}"
    if not fresh_run_dir(run):
        return run
    env = {"RUN_DIR": f"./{run.relative_to(ROOT)}", "RCD_CONFIG": config, "COMPOSE_FILE": COMPOSE_FILE, "IDS_RULES": IDS_RULES}
    if not start_stack(run, env):
        return run
    images = json.loads(EXP1_MANIFEST.read_text())["images"]
    verify_startup(run, images, CONTROLLER_CMD)  # wrong stack: no traffic, the batch stops
    verify_cpu_lock(run)
    mon = HostMonitor(run / "host_samples.csv")
    mon.start()
    r = sh(f"docker exec -e RCD_H2_STREAMS={h2_streams} -e RCD_DUPLEX_RATE={int(duplex_rate)} "
           f"-e RCD_MQTT_CRIU_COMPAT={int(mqtt_compat)} "
           f"-e RCD_FRONT_FQ={int(fq_pacing)} -e RCD_H2_MAX_REQUESTS={h2_max_requests or ''} -e RCD_HONEY_BLOB={int(honey_blob)} -e RCD_A_MODE={a_mode} "
           f"rcd-lab python3 /work/lab/{script} --proto {proto} --seconds {seconds} "
           f"--out /work/{run.relative_to(ROOT)}", env, check=False, timeout=1200)
    mon.stop.set()
    (run / "lab_stdout.txt").write_text(r.stdout + r.stderr)
    verify_allocation(run, images)
    verify_cpu_lock(run)
    sh("docker compose stop controller ids", env, check=False)
    sh(f"docker exec rcd-lab chown -R {os.getuid()}:{os.getgid()} /work/{run.relative_to(ROOT)}", check=False)
    print(f"{run.name}: exit={r.returncode}", flush=True)
    return run


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--protos", nargs="+", default=["ssh", "h2", "mqtt"])
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--start-rep", type=int, default=1, help="first repetition to run; earlier reps are not generated")
    ap.add_argument("--seconds", type=int, default=60)
    ap.add_argument("--out", type=Path, default=ROOT / "results/trial/exp1_spe/manual")
    ap.add_argument("--config", default="experiments/exp1_spe/baseline/controller.yaml", help="controller config relative to /etc/rcd/")
    ap.add_argument("--script", default="exp1_tls.py", help="lab script in lab/")
    ap.add_argument("--h2-streams", type=int, default=1, help="concurrent HTTP/2 streams; trial option")
    ap.add_argument("--duplex-rate", action="store_true", help="also shape traffic towards attacker; trial option")
    ap.add_argument("--mqtt-criu-compat", action="store_true", help="trial: dedicated lab broker outside host path-attached AppArmor profile")
    ap.add_argument("--fq-pacing", action="store_true", help="trial: fq maxrate on stable frontend public egress")
    ap.add_argument("--h2-max-requests", type=int, default=0, help="nginx http2_max_requests; 0 keeps nginx default")
    ap.add_argument("--honey-blob", action="store_true", help="pilot D: honey serves its own blob.bin (exp1_spe_content.py)")
    ap.add_argument("--a-mode", choices=["", "a", "noa"], default="", help="trial A: source-IP trees; a moves attacker only, noa both")
    a = ap.parse_args()
    if not 1 <= a.start_rep <= a.reps:
        ap.error("require 1 <= --start-rep <= --reps")
    pin_orchestration()
    for rep in range(a.start_rep, a.reps + 1):
        for proto in a.protos:
            run_one(proto, rep, a.seconds, a.out, a.config, a.script, a.h2_streams, a.duplex_rate,
                    a.mqtt_criu_compat, a.fq_pacing, a.h2_max_requests, a.honey_blob, a.a_mode)


if __name__ == "__main__":
    main()
