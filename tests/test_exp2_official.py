"""Exp2 official build: arm definitions, matched plan, common analyzer and the shared clone job."""
import ast
import csv
import json
import os
from pathlib import Path
from types import SimpleNamespace as NS

import dpkt
import pytest

from experiments.exp2 import analysis, study

ROOT = Path(__file__).resolve().parents[1]


def test_every_arm_shares_hardware_workload_and_honey_port():
    for arm in study.ALL:
        env, cfg = study.environment(arm), study.config(arm)
        assert "experiments/exp2/compose.common.yaml" in env["COMPOSE_FILE"] and "experiments/compose.locked.yaml" in env["COMPOSE_FILE"]
        assert (env["CONTROLLER_CPU_QUOTA"], env["CONTROLLER_MEM"]) == ("0", "2g")
        assert cfg["honey_ports"] == [2] and cfg["clone"]["honeydata"] is False
        lab = study.lab_env(arm)
        assert (lab["RCD_CLONE_PORTS"], lab["RCD_GOLDEN_IMAGE"], lab["RCD_VM_MEM_MB"]) == ("2", study.GOLDEN, "2048")
        assert ("RCD_VM_DIRECT_BOOT" in lab) == (arm == "direct_boot")
        assert 'msg:"MIGRATE"; flags:PA; threshold:type threshold,track by_dst,count 100,seconds 60' in study.rule_text(arm)
        assert study.command(arm)[1:3] == ["--default-log-level", "30"]


def test_baseline_is_author_code_and_controls_do_not_react():
    assert study.command("baseline")[-1] == study.command("baseline_control")[-1] == "rcd_controller.author_kvm_baseline"
    assert study.compose_overlay("baseline") == Path("experiments/exp2/baseline/compose.yaml")
    assert "ack_during_clone" not in study.config("baseline")["clone"] and study.config("baseline")["clone"]["blocking"]
    assert [study.config(a)["react"] for a in study.ALL] == [a not in study.CONTROLS for a in study.ALL]
    overlay = (ROOT / "experiments/exp2/baseline/compose.yaml").read_text()
    assert study.AUTHOR_COMMIT in overlay and study.AUTHOR_COMMIT == json.loads(
        (ROOT / "experiments/exp2/baseline/author_source_manifest.json").read_text())["commit"]


def test_ablations_remove_one_module_and_candidates_stay_explicit():
    full = study.config("blocking_full")
    assert full["clone"]["blocking"] and full["clone"]["ack_during_clone"] and full["ts_wallclock"]
    assert full["preserve_transport_metadata"] and full["handover_integrity"] and "exposure_budget" not in full["clone"]
    changed = lambda arm: {k for k in full if study.config(arm)[k] != full[k]}  # noqa: E731
    assert study.config("without_ack")["clone"]["ack_during_clone"] is False and changed("without_ack") == {"clone"}
    assert changed("without_clock") == {"ts_wallclock"} and changed("without_handover") == {"handover_integrity"}
    assert changed("without_transport") == {"preserve_transport_metadata", "ts_wallclock"}
    assert study.config("async")["clone"]["blocking"] is False
    assert study.config("hybrid_k10")["clone"]["exposure_budget"] == 10 and study.config("hybrid_k10")["clone"]["blocking"]
    assert study.config("prepare_70")["clone"]["prepare_msg"] == "PREPARE"
    assert 'msg:"PREPARE"' in study.rule_text("prepare_70") and "count 70," in study.rule_text("prepare_70")
    assert 'PREPARE' not in study.rule_text("blocking_full")


def test_plan_pairs_each_arm_with_its_control_in_every_block():
    from experiments.exp2.run import plan
    tasks = plan(["baseline", "blocking_full", "hybrid_k5"], 3)
    for rep in (1, 2, 3):
        assert sorted(a for r, a in tasks if r == rep) == sorted(["baseline", "baseline_control", "blocking_full", "hybrid_k5", "rebuild_control"])
    assert tasks == plan(["baseline", "blocking_full", "hybrid_k5"], 3)


def test_continuation_keeps_original_block_order_and_paired_controls():
    from experiments.exp2.run import PROTOCOL, plan
    protocol = json.loads(PROTOCOL.read_text())
    full = plan(protocol["arms"], protocol["repetitions_per_arm"])
    remaining = plan(protocol["arms"], protocol["repetitions_per_arm"], first_rep=2)
    assert remaining == full[14:] and len(remaining) == 266
    assert not set(remaining) & set(full[:14])
    for rep in range(2, 21):
        assert {arm for r, arm in remaining if r == rep} == set(protocol["arms"]) | set(study.CONTROLS)


@pytest.mark.parametrize("first_rep", ["0", "21"])
def test_invalid_continuation_block_stops_before_startup(monkeypatch, first_rep):
    from experiments.exp2 import run
    monkeypatch.setattr("sys.argv", ["exp2", "--stage", "official", "--first-rep", first_rep,
                                    "--out", "results/official/exp2/invalid"])
    with pytest.raises(SystemExit) as error:
        run.main()
    assert error.value.code == 2


@pytest.mark.parametrize("stage", ["trial", "preflight", "official"])
def test_demo_output_accepts_only_trial_stage(monkeypatch, stage):
    from experiments.exp2 import run

    class ReachedPrepare(Exception):
        pass

    def stop_before_startup():
        raise ReachedPrepare

    monkeypatch.setattr("sys.argv", ["exp2", "--stage", stage, "--out", "submission/demo/runs/test"])
    monkeypatch.setattr(run, "prepare", stop_before_startup)
    if stage == "trial":
        with pytest.raises(ReachedPrepare):
            run.main()
    else:
        with pytest.raises(SystemExit) as error:
            run.main()
        assert error.value.code == 2


def frame(src, dst, sport, dport, seq, data, ttl, tsval):
    tcp = dpkt.tcp.TCP(sport=sport, dport=dport, seq=seq, ack=1, flags=dpkt.tcp.TH_ACK | dpkt.tcp.TH_PUSH, data=data,
                       opts=b"\x01\x01\x08\x0a" + tsval.to_bytes(4, "big") + b"\0\0\0\0")
    tcp.off = 8
    ip = dpkt.ip.IP(src=bytes(map(int, src.split("."))), dst=bytes(map(int, dst.split("."))), p=6, ttl=ttl, data=tcp)
    ip.len = len(ip)
    mac = lambda host: bytes.fromhex("0000000000" + host.split(".")[-1].zfill(2))  # noqa: E731
    return bytes(dpkt.ethernet.Ethernet(src=mac(src), dst=mac(dst), data=ip))


@pytest.fixture
def synthetic_run(tmp_path):
    """Alert at 100; victim also serves 101; clone serves 101..125 behind one extra hop, clock +500 ms."""
    run, t0, reply = tmp_path / "arm" / "r1", 1000.0, analysis.REPLY.encode()
    (run / "controller").mkdir(parents=True)
    send = lambda i: t0 + .2 * i + (4.0 if i > 101 else 0)  # noqa: E731
    with (run / "a1.pcap").open("wb") as fh:
        writer = dpkt.pcap.Writer(fh)
        for i in range(1, 126):
            request = f"sent={i} Hello, server1 test".encode()
            rtt = 4.155 if i == 101 else .155
            post = i >= 101
            writer.writepkt(frame("10.0.0.3", "10.0.0.1", 40000, 11111, 1000 + 40 * i, request, 64, 0), send(i))
            arrival = send(i) + rtt
            writer.writepkt(frame("10.0.0.1", "10.0.0.3", 11111, 40000, 5000 + 40 * i, reply, 63 if post else 64,
                                  int(arrival * 1000) + (500 if post else 0)), arrival)
    with (run / "rtt_a1.csv").open("w", newline="") as fh:
        rows = csv.writer(fh)
        rows.writerow(["i", "t_send", "rtt_ms", "reply"])
        rows.writerows([i, send(i), 4155.0 if i == 101 else 155.0, analysis.REPLY] for i in range(1, 126))
    for name, ids in (("victim", range(1, 102)), ("clone2", range(101, 126))):
        with (run / f"{name}_server.csv").open("w", newline="") as fh:
            csv.writer(fh).writerows([send(i), "10.0.0.3:40000", f"sent={i} Hello, server1 test"] for i in ids)
    alert, cut = send(100) + .01, send(101) + 4.1
    events = [(alert, "alert", {"msg": "MIGRATE", "c2s_pkts": 100, "alert_request_id": 100}),
              (alert, "clone_requested", {}), (cut - .05, "clone_ready", {"clone": {"kpi2_ready_s": 4.05, "port": 2}}),
              (cut - .04, "handover_start", {"c2s_pkts": 101}), (cut - .03, "handover_done", {})]
    with (run / "controller/events.csv").open("w", newline="") as fh:
        rows = csv.writer(fh)
        rows.writerow(["t", "event", "flow", "detail"])
        rows.writerows([t, name, "flow", json.dumps(detail)] for t, name, detail in events)
    (run / "controller/samples.csv").write_text("t,proc_cpu_pct,proc_rss_mb\n1,2.0,50\n2,4.0,52\n")
    (run / "meta.json").write_text(json.dumps({"count": 125}))
    (run / "study.json").write_text(json.dumps({"arm": "arm"}))
    (tmp_path / "control_map.json").write_text("{}")
    return run


def test_analyzer_reports_exposure_continuity_pause_and_fingerprint(synthetic_run):
    m = analysis.run_metrics(synthetic_run)
    assert (m["alert_request_id"], m["first_clone_request_id"], m["lost"]) == (100, 101, 0)
    assert m["alert_at_100"] and m["redirected"] and m["cut_by_101"] and m["no_loss"] and m["no_rst"]
    assert (m["victim_post_alert_requests"], m["victim_unexposed"]) == (1, False)
    assert m["victim_post_alert_bytes"] == len("sent=101 Hello, server1 test")
    assert (m["requests_missing"], m["requests_duplicated"], m["exactly_once"]) == (0, 1, False)
    assert m["pause_ms"] == pytest.approx(4000) and m["rtt_post_cut_shift_ms"] == pytest.approx(0)
    assert m["no_extra_hop"] is False and m["server_ttls"] == [63, 64]
    assert m["same_ip_mac"] and m["size_unchanged"] and m["header_unchanged"]
    assert m["ts_clock_step_ms"] == pytest.approx(500, abs=2)
    assert m["kpi2_ready_s"] == 4.05 and m["controller_rss_mb_max"] == 52
    runs = analysis.cohort(synthetic_run.parents[1])
    assert len(runs) == 1 and (synthetic_run.parents[1] / "aggregate.csv").exists()


def test_analyzer_keeps_unknown_when_nothing_was_redirected(synthetic_run):
    (synthetic_run / "clone2_server.csv").unlink()
    events = synthetic_run / "controller/events.csv"
    events.write_text("".join(line for line in events.read_text().splitlines(True) if "handover" not in line))
    m = analysis.run_metrics(synthetic_run)
    assert m["redirected"] is False and m["cut_by_101"] is False and m["first_clone_request_id"] is None
    assert m["header_unchanged"] is None and m["same_ip_mac"] is None and m["ts_clock_step_ms"] is None
    assert m["victim_post_alert_requests"] == 1 and m["requests_missing"] == 24


def test_prepare_and_migrate_share_one_clone_job():
    source = ROOT / "controller/rcd_controller/app.py"
    methods = [n for n in ast.walk(ast.parse(source.read_text())) if isinstance(n, ast.FunctionDef) and n.name == "clone_port"]
    namespace = {"hub": NS(sleep=lambda s: None)}
    module = ast.Module(body=[ast.ImportFrom(module="__future__", names=[ast.alias(name="annotations")], level=0), *methods], type_ignores=[])
    exec(compile(ast.fix_missing_locations(module), str(source), "exec"), namespace)
    calls = []
    controller = NS(clone_jobs={}, request_clone=lambda key, f, pillar: calls.append(key) or 2)
    assert namespace["clone_port"](controller, "k", None, "C") == 2
    assert namespace["clone_port"](controller, "k", None, "C") == 2 and calls == ["k"]

    def fail(key, f, pillar):
        raise OSError("manager down")
    controller = NS(clone_jobs={}, request_clone=fail)
    for _ in range(2):
        with pytest.raises(OSError):
            namespace["clone_port"](controller, "k", None, "C")


@pytest.mark.parametrize("attempts_allowed", [3, 5])
def test_official_protocol_arms_and_block_exclusion(tmp_path, monkeypatch, attempts_allowed):
    from experiments.exp2 import run
    protocol = json.loads(run.PROTOCOL.read_text())
    tasks = run.plan(protocol["arms"], protocol["repetitions_per_arm"])
    assert set(protocol["arms"]) <= set(study.ALL) and len(tasks) == protocol["total_runs"]
    assert len([arm for rep, arm in tasks if rep == 1]) == protocol["runs_per_block"]

    monkeypatch.setattr(run, "ROOT", tmp_path)
    root = tmp_path / "results/official/exp2/campaign"
    for arm, rep in (("baseline", 1), ("baseline", 2), ("prepare_70", 2)):
        (root / arm / f"r{rep}").mkdir(parents=True)
    destination = run.exclude_block(root, tasks, 2, {"max_attempts_per_block": attempts_allowed}, "test")
    assert (root / "baseline/r1").exists() and not (root / "baseline/r2").exists() and not (root / "prepare_70/r2").exists()
    assert destination.name == "block02_attempt01" and (destination / "prepare_70/r2").exists()
    receipt = json.loads((destination / "exclusion.json").read_text())
    assert receipt["included_in_official_N"] is False
    assert receipt["attempts_allowed"] == attempts_allowed


def test_housekeeping_guard_reads_run_samples(tmp_path):
    from experiments.exp2 import run
    guard = json.loads(run.PROTOCOL.read_text())["housekeeping_guard"]
    for name, values in (("quiet", (2.0, 6.0)), ("busy", (2.0, 98.0))):
        (tmp_path / name).mkdir()
        (tmp_path / name / "host_samples.csv").write_text("t,housekeeping_cpu_pct\n" + "".join(f"0,{v}\n" for v in values))
    assert run.housekeeping_load(tmp_path / "quiet", guard) == {"mean_cpu_pct": 4.0, "limit_cpu_pct": 10, "within_limit": True}
    assert run.housekeeping_load(tmp_path / "busy", guard)["within_limit"] is False
    assert json.loads((tmp_path / "busy/housekeeping_load.json").read_text())["mean_cpu_pct"] == 50.0


@pytest.mark.parametrize("reason,elapsed,expected", [
    ("housekeeping CPU load above limit in baseline/r19", 0, [180]),
    ("housekeeping CPU load above limit in baseline/r19", 60, [120]),
    ("housekeeping CPU load above limit in baseline/r19", 180, []),
    ("operational anomaly in baseline/r19", 0, []),
])
def test_retry_delay_precedes_thermal_guard(tmp_path, monkeypatch, reason, elapsed, expected):
    from experiments.exp2 import retry_cooldown

    monkeypatch.setattr(retry_cooldown.run, "ROOT", tmp_path)
    campaign = tmp_path / "results/official/exp2/campaign"
    exclusion = tmp_path / "results/trial/exp2/runtime_exclusions/campaign/block19_attempt01/exclusion.json"
    exclusion.parent.mkdir(parents=True)
    exclusion.write_text(json.dumps({"rep": 19, "attempt": 1, "reason": reason}))
    os.utime(exclusion, (1_000, 1_000))
    monkeypatch.setattr(retry_cooldown.time, "time", lambda: 1_000 + elapsed)
    calls = []
    monkeypatch.setattr(retry_cooldown.time, "sleep", calls.append)

    def thermal_guard(sensor, limits, receipt):
        calls.append("thermal")
        return True

    assert retry_cooldown.wait_before_thermal_admission(thermal_guard, None, {}, campaign / "runtime_wait.json")
    assert calls == [*expected, "thermal"]
