import hashlib
import json

import pytest

from experiments.exp1.run import ROOT, continuation_first_rep, run_folder, tasks


def previous_cohort(tmp_path):
    protocol_path = "experiments/exp1/screening_protocol.json"
    current_protocol = json.loads((ROOT / protocol_path).read_text())
    old_protocol = {**current_protocol, "repetitions_per_cell": 20, "total_runs": 520}
    old_protocol.pop("owner_selection_policy", None)
    files = {"experiments/exp1/run.py": b"old scheduler", "engine.py": b"fixed measurement",
             protocol_path: json.dumps(old_protocol).encode()}
    for name, body in files.items():
        p = tmp_path / "source" / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(body)
    previous = {"stage": "screening", "seed": 20261105, "count": 250, "icmp": {},
                "images": {"controller": "fixed-image"}, "kernel": "same-kernel", "clocksource": "tsc",
                "host_python": "same-python", "host_packages": {}, "reps": 20,
                "source_hashes": {name: hashlib.sha256(body).hexdigest() for name, body in files.items()}}
    (tmp_path / "manifest.json").write_text(json.dumps(previous))
    current = {**previous, "source_hashes": {**previous["source_hashes"],
                "experiments/exp1/run.py": "new scheduler",
                protocol_path: hashlib.sha256((ROOT / protocol_path).read_bytes()).hexdigest()}}
    return current


def finalize(run):
    run.mkdir(parents=True)
    # Even a failed method is retained as a completed observation.
    for name in ("meta.json", "integrity_run.json", "allocation.json", "study.json"):
        (run / name).write_text('{"method_success": false}')


def test_continuation_keeps_complete_blocks_and_does_not_import_partial_block(tmp_path):
    current = previous_cohort(tmp_path)
    for rep in range(1, 5):
        for task in tasks("screening", rep):
            finalize(run_folder(tmp_path, task, rep))
    finalize(run_folder(tmp_path, tasks("screening", 5)[0], 5))
    first, _ = continuation_first_rep(tmp_path, current)
    assert first == 5
    assert sum(len(tasks("screening", rep)) for rep in range(first, 9)) == 104


def test_ablation_continuation_retains_four_blocks_and_schedules_only_672(tmp_path):
    current = previous_cohort(tmp_path)
    previous = json.loads((tmp_path / 'manifest.json').read_text())
    previous['stage'] = current['stage'] = 'ablation_campaign'
    (tmp_path / 'manifest.json').write_text(json.dumps(previous))
    for rep in range(1, 5):
        for task in tasks('ablation_campaign', rep):
            finalize(run_folder(tmp_path, task, rep))
    # A partially finished block must never become a retained complete block.
    for task in tasks('ablation_campaign', 5)[:17]:
        finalize(run_folder(tmp_path, task, 5))
    first, _ = continuation_first_rep(tmp_path, current)
    assert first == 5
    assert sum(len(tasks('ablation_campaign', rep)) for rep in range(1, first)) == 168
    assert sum(len(tasks('ablation_campaign', rep)) for rep in range(first, 21)) == 672


def test_ablation_cli_allows_new_root_continuation_before_preparation(tmp_path, monkeypatch):
    import sys
    from experiments.exp1 import run as study
    monkeypatch.setattr(sys, 'argv', ['study', '--stage', 'ablation_campaign', '--out',
                                    str(tmp_path / 'new'), '--continue-from', str(tmp_path / 'old')])
    def prepared():
        raise RuntimeError('preparation reached')
    monkeypatch.setattr(study, 'prepare', prepared)
    with pytest.raises(RuntimeError, match='preparation reached'):
        study.main()


def test_ablation_cli_rejects_same_root_continuation(tmp_path, monkeypatch):
    import sys
    from experiments.exp1 import run as study
    monkeypatch.setattr(sys, 'argv', ['study', '--stage', 'ablation_campaign', '--out',
                                    str(tmp_path), '--continue-from', str(tmp_path)])
    with pytest.raises(SystemExit):
        study.main()


def test_continuation_rejects_changed_measurement_code(tmp_path):
    current = previous_cohort(tmp_path)
    current["source_hashes"]["engine.py"] = "different engine"
    with pytest.raises(RuntimeError, match="Measurement source differs"):
        continuation_first_rep(tmp_path, current)


def test_continuation_rejects_changed_hardware_environment(tmp_path):
    current = previous_cohort(tmp_path)
    current["images"] = {"controller": "different-image"}
    with pytest.raises(RuntimeError, match="profile differs: images"):
        continuation_first_rep(tmp_path, current)


def test_continuation_rejects_changed_operational_guard(tmp_path):
    current = previous_cohort(tmp_path)
    current['measurement_guard'] = {'max_cpu_package_c': 90}
    with pytest.raises(RuntimeError, match='measurement_guard'):
        continuation_first_rep(tmp_path, current)


def test_continuation_rejects_changed_host_policy(tmp_path):
    current = previous_cohort(tmp_path)
    current['host_policy'] = {'lab_max_khz':4000000}
    with pytest.raises(RuntimeError, match='host_policy'):
        continuation_first_rep(tmp_path, current)


def test_continuation_does_not_import_flagged_environment_with_complete_artifacts(tmp_path):
    current = previous_cohort(tmp_path)
    for task in tasks('screening', 1):
        finalize(run_folder(tmp_path, task, 1))
    rejected = run_folder(tmp_path, tasks('screening', 1)[0], 1)
    (rejected/'environment_invalid.json').write_text('{}')
    first, _ = continuation_first_rep(tmp_path, current)
    assert first == 1


def test_official_baseline_has_six_cases_and_same_case_controls():
    plan = tasks('baseline_campaign', 1)
    primary = [task for task in plan if task[0] == 'baseline' and not task[3]]
    assert len(plan) == 14
    assert {(task[1], task[2]) for task in primary} == {
        (case, env) for case in ('one', 'two', 'seq') for env in ('nosat', 'sat')}
    assert {task[0] for task in plan} == {'baseline', 'baseline_control'}
    assert all(('baseline_control', *task[1:]) in plan for task in plan if task[0] == 'baseline')


@pytest.mark.parametrize('allow',[False,True])
def test_irq_renumbering_requires_explicit_opt_in(tmp_path,allow):
    current=previous_cohort(tmp_path)
    previous=json.loads((tmp_path/'manifest.json').read_text())
    previous['resource_profile']={'cpu_partition':'root','irq_affinity':{'1':'0-1,8-15','2':'0-15'}}
    (tmp_path/'manifest.json').write_text(json.dumps(previous))
    current['resource_profile']={'cpu_partition':'root','irq_affinity':{'3':'0-15','4':'0-1,8-15'}}
    if allow:
        assert continuation_first_rep(tmp_path,current,True)[0]==1
    else:
        with pytest.raises(RuntimeError,match='resource_profile'):
            continuation_first_rep(tmp_path,current)


@pytest.mark.parametrize('change',['affinity','count','partition'])
def test_irq_opt_in_still_rejects_resource_changes(tmp_path,change):
    current=previous_cohort(tmp_path)
    previous=json.loads((tmp_path/'manifest.json').read_text())
    previous['resource_profile']={'cpu_partition':'root','irq_affinity':{'1':'0-1,8-15'}}
    (tmp_path/'manifest.json').write_text(json.dumps(previous))
    current['resource_profile']={'cpu_partition':'root','irq_affinity':{'2':'0-1,8-15'}}
    if change=='affinity':current['resource_profile']['irq_affinity']['2']='2-7'
    if change=='count':current['resource_profile']['irq_affinity']['3']='0-1,8-15'
    if change=='partition':current['resource_profile']['cpu_partition']='member'
    with pytest.raises(RuntimeError,match='profile differs'):
        continuation_first_rep(tmp_path,current,True)
