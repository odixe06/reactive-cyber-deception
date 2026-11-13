"""Frozen Exp1 methods, rule, hardware composition and matching controls."""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
METHODS = ("baseline", "full", "without_transport", "without_handover", "without_isolation")
CONTROLS = ("baseline_control", "full_control", "reactive_control")
CANDIDATES = ("timestamp_clock",)
REQUEST_PPS, SATURATORS, SAT_PAYLOAD, SEED = 2000, 30, 56, 20261105


def folder(arm):
    if arm in CANDIDATES:
        return Path("candidates") / arm
    if arm in ("baseline", "full"):
        return Path(arm)
    if arm in CONTROLS:
        return Path("controls") / arm.removesuffix("_control")
    return Path("ablation_no_" + arm.removeprefix("without_"))


def method_folder(arm):
    return folder({"baseline_control": "baseline", "full_control": "full",
                   "reactive_control": "without_isolation"}.get(arm, arm))


def config_path(arm, case):
    name = "control" if arm in CONTROLS else "controller"
    if case == "seq":
        name += "_seq"
    return Path("experiments/exp1") / method_folder(arm) / f"{name}.yaml"


def config(arm, case):
    cfg = {"mode": "reactive", "protected": [{"ip": "10.0.0.1", "mac": "00:00:00:00:00:01", "port": 1, "asset": "victim1"}],
           "honey_ports": [2], "ids_port": 4, "clone": {"enabled": False},
           "on_repeat_alert": "revert" if case == "seq" else "ignore", "react": arm not in CONTROLS,
           "cia_map": {"MIGRATE": "C"}, "default_pillar": "C", "metrics_dir": "/data/metrics", "sample_period_s": .2}
    if arm not in ("baseline", "baseline_control"):
        cfg.update({"handshake_at_alert": True, "handover_wait_quiescent_s": 2.0,
                    "preserve_transport_metadata": arm != "without_transport",
                    "handover_integrity": arm != "without_handover",
                    # Final transport group = metadata preservation + timestamp clock correction.
                    "ts_wallclock": arm != "without_transport",
                    "icmp_flow_cache": arm not in ("without_isolation", "reactive_control")})
    return cfg


def write_configs():
    paths = []
    for arm in METHODS + CANDIDATES + CONTROLS:
        for case in ("one", "seq"):
            path = ROOT / config_path(arm, case)
            path.parent.mkdir(parents=True, exist_ok=True)
            text = yaml.safe_dump(config(arm, case), sort_keys=False)
            if not path.exists() or path.read_text() != text:
                path.write_text(text)
            paths.append(path)
    return paths


def environment(arm, case):
    compose = Path("experiments/exp1") / method_folder(arm) / "compose.yaml"
    return {"COMPOSE_FILE": ":".join(str(ROOT / p) for p in ("compose.yaml", "experiments/exp1/compose.common.yaml", "experiments/compose.locked.yaml", compose)),
            "RCD_CONFIG": str(config_path(arm, case)),
            "IDS_RULES": "/paper-exp1/baseline/snort.rules", "CONTROLLER_CPU_QUOTA": "0",
            "CONTROLLER_MEM": "2g", "RCD_HANDSHAKE_AT_ALERT": "1"}


def control_for(arm):
    return "baseline_control" if arm == "baseline" else "reactive_control" if arm == "without_isolation" else "full_control"
