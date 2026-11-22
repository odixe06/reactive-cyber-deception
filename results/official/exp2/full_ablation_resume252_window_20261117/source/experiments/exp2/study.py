"""Exp2 arms: controller config, Snort rule, Compose overlays and lab environment.

Hardware, images, VM size, delay, workload and golden image are identical for every arm;
arms differ only in controller logic/config (and the rule, for the PREPARE candidates).
"""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
SEED, COUNT = 20261116, 125  # Fig. 5: ~125 packets
GOLDEN = "/work/lab/images/victim-no-honeydata.qcow2"
DIRECT_BOOT = "/work/lab/images/exp2-direct-boot"
AUTHOR_COMMIT = "e4e3eb16061c59fd780274b41919caefa17def61"

# Rebuild arms as differences from FULL (paper flow: blocking until the clone is ready).
FULL = {"blocking": True, "ack": True, "clock": True, "transport": True, "handover": True}
ABLATIONS = {
    "without_ack": {"ack": False},
    "without_clock": {"clock": False},
    "without_transport": {"transport": False, "clock": False},  # the clock needs the preserved timestamp option
    "without_handover": {"handover": False},
}
ARMS = {
    "blocking_full": {},
    **ABLATIONS,
    # Candidates outside the paper (trial 2026-11-16), screened before the official full is fixed.
    "direct_boot": {"direct_boot": True},
    "async": {"blocking": False},
    **{f"hybrid_k{k}": {"budget": k} for k in (5, 10, 15, 20)},
    **{f"prepare_{p}": {"budget": 0, "prepare": p} for p in (70, 80)},
    # Same ablations when the clone is already ready at the MIGRATE alert (no waiting phase).
    **{f"prepare_70_{name}": {"budget": 0, "prepare": 70, **diff} for name, diff in ABLATIONS.items()},
}
BASELINE = ("baseline", "baseline_control")
CONTROLS = ("baseline_control", "rebuild_control")
ALL = ("baseline",) + tuple(ARMS) + CONTROLS


def features(arm):
    return {**FULL, **ARMS.get(arm, {})}


def control_for(arm):
    return "baseline_control" if arm == "baseline" else "rebuild_control"


def config(arm):
    cfg = {"mode": "reactive",
           "protected": [{"ip": "10.0.0.1", "mac": "00:00:00:00:00:01", "port": 1, "asset": "victim1"}],
           "honey_ports": [2], "ids_port": 4, "on_repeat_alert": "ignore", "react": arm not in CONTROLS,
           "cia_map": {"MIGRATE": "C"}, "default_pillar": "C",
           "clone": {"enabled": True, "blocking": True, "honeydata": False,
                     "manager_url": "http://lab:8081", "timeout_s": 200},
           "metrics_dir": "/data/metrics", "sample_period_s": .2}
    if arm in BASELINE:
        return cfg
    f = features(arm)
    cfg["clone"].update(blocking=f["blocking"], ack_during_clone=f["ack"])
    if "budget" in f:
        cfg["clone"]["exposure_budget"] = f["budget"]
    if "prepare" in f:
        cfg["clone"]["prepare_msg"] = "PREPARE"
    cfg.update(handshake_at_alert=True, handover_wait_quiescent_s=2.0,
               preserve_transport_metadata=f["transport"], handover_integrity=f["handover"],
               ts_wallclock=f["clock"])
    return cfg


def rule_text(arm):
    """Paper Listing 1; PREPARE candidates add an earlier warning with the same match."""
    rule = ('alert tcp any any -> 10.0.0.1 any (msg:"{}"; flags:PA; '
            'threshold:type threshold,track by_dst,count {},seconds 60; sid:{};)\n')
    text = "# Paper Listing 1.\n" + rule.format("MIGRATE", 100, 1000001)
    prepare = features(arm).get("prepare") if arm not in BASELINE else None
    if prepare:
        text += "# Trial 2026-11-16, outside the paper: early warning starts the clone.\n" + rule.format("PREPARE", prepare, 1000003)
    return text


def rule_path(arm):
    prepare = features(arm).get("prepare") if arm not in BASELINE else None
    return Path("experiments/exp2/rules") / (f"prepare_{prepare}.rules" if prepare else "migrate.rules")


def config_path(arm):
    return Path("experiments/exp2/configs") / f"{arm}.yaml"


def write_configs():
    paths = []
    for arm in ALL:
        for path, text in ((config_path(arm), yaml.safe_dump(config(arm), sort_keys=False)), (rule_path(arm), rule_text(arm))):
            path = ROOT / path
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.exists() or path.read_text() != text:
                path.write_text(text)
            if path not in paths:
                paths.append(path)
    return paths


def compose_overlay(arm):
    return Path("experiments/exp2") / ("baseline/compose.yaml" if arm in BASELINE else "rebuild.compose.yaml")


def environment(arm):
    files = ("compose.yaml", "experiments/exp2/compose.common.yaml", "experiments/compose.locked.yaml", compose_overlay(arm))
    return {"COMPOSE_FILE": ":".join(str(ROOT / p) for p in files), "RCD_CONFIG": str(config_path(arm)),
            "IDS_RULES": "/paper-exp2/rules/" + rule_path(arm).name, "CONTROLLER_CPU_QUOTA": "0",
            "CONTROLLER_MEM": "2g", "RCD_HANDSHAKE_AT_ALERT": "1"}


def lab_env(arm):
    """Clone manager: authors' honey port 2, the same victim image and VM size for every arm."""
    env = {"RCD_CLONE_PORTS": "2", "RCD_GOLDEN_IMAGE": GOLDEN, "RCD_VM_MEM_MB": "2048"}
    if arm not in BASELINE and features(arm).get("direct_boot"):
        env["RCD_VM_DIRECT_BOOT"] = DIRECT_BOOT
    return env


def command(arm):
    module = "rcd_controller.author_kvm_baseline" if arm in BASELINE else "rcd_controller.app"
    return ["ryu-manager", "--default-log-level", "30", "--ofp-tcp-listen-port", "6653", module]
