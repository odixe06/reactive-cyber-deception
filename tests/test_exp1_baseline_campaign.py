import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from experiments.exp1 import baseline_campaign as campaign
from experiments.exp1 import run as study


def staged_run(tmp_path, monkeypatch):
    root = tmp_path / 'validation'
    run = root / 'baseline/one_nosat_r1'
    run.mkdir(parents=True)
    (root / 'manifest.json').write_text(json.dumps({'source_hashes': {}}))
    for name in ('meta.json', 'study.json', 'cpu_lock_before_workload.json', 'cpu_lock.json',
                 'allocation.json', 'background_budget_before_workload.json',
                 'background_budget_after_workload.json'):
        (run / name).write_text('{}')
    (run / 'outcome.json').write_text(json.dumps({'completed': True, 'returncode': 0}))
    (run / 'integrity_run.json').write_text('[]')
    monkeypatch.setattr(campaign, 'ROOT', tmp_path)
    monkeypatch.setattr(campaign, 'tasks', lambda *a: [('baseline', 'one', 'nosat', False)])
    monkeypatch.setattr(campaign, 'run_metrics', lambda *a: {
        'daq_counters_known': True, 'daq_dropped': 0, 'reply_coverage_min': 0,
        'handover_route_success_all': False})
    return root, run


def test_validation_does_not_select_on_deception_success(tmp_path, monkeypatch):
    root, _ = staged_run(tmp_path, monkeypatch)
    assert campaign.audit_stage(root, 'baseline_runtime_validation', 1)['checked_runs'] == 1


def test_validation_rejects_missing_profile_evidence(tmp_path, monkeypatch):
    root, run = staged_run(tmp_path, monkeypatch)
    (run / 'background_budget_after_workload.json').unlink()
    with pytest.raises(RuntimeError, match='Missing stage artifact'):
        campaign.audit_stage(root, 'baseline_runtime_validation', 1)


def test_validation_exclusion_cannot_be_hidden_by_replacement(tmp_path, monkeypatch):
    root, _ = staged_run(tmp_path, monkeypatch)
    rejected = tmp_path / 'results/trial/exp1/runtime_exclusions' / root.name / 'block01_attempt01'
    rejected.mkdir(parents=True)
    (rejected / 'exclusion.json').write_text('{}')
    with pytest.raises(RuntimeError, match='operational exclusion'):
        campaign.audit_stage(root, 'baseline_runtime_validation', 1)


def test_campaign_profile_rejects_partition_or_irq_drift(tmp_path):
    expected = {'cpu_partition': 'root', 'irq_affinity': {'1': '0-1,8-15'}}
    (tmp_path / 'cpu_lock.json').write_text(json.dumps({**expected, 'cpu_partition': 'member'}))
    with pytest.raises(RuntimeError, match='profile changed'):
        study.verify_resource_profile(tmp_path, expected)


def test_resource_profile_change_blocks_continuation(tmp_path):
    (tmp_path / 'manifest.json').write_text(json.dumps({'resource_profile': {'cpu_partition': 'member'}}))
    with pytest.raises(RuntimeError, match='resource_profile'):
        study.continuation_first_rep(tmp_path, {'resource_profile': {'cpu_partition': 'root'}})


def test_lingering_group_is_recorded_without_blocking_fixed_budget(tmp_path, monkeypatch):
    from scripts import exp1_kaggle_budget as budget
    expected = {'cpu_partition': 'root'}
    (tmp_path / 'cpu_lock.json').write_text(json.dumps(expected))
    for name, value in [('cpu.max', '200000 100000'), ('cpuset.cpus.effective', '8-15'),
                        ('io.max', '259:0 rbps=16777216 wbps=16777216'),
                        ('cgroup.events', 'populated 1\nfrozen 0')]:
        (tmp_path / name).write_text(value)
    monkeypatch.setattr(budget, 'CGROUP', tmp_path)
    monkeypatch.setattr(budget, 'verify_budget', lambda: None)
    study.verify_resource_profile(tmp_path, expected)
    assert 'populated 1' in (tmp_path / 'background_budget_campaign_start.json').read_text()
    (tmp_path / 'cgroup.events').write_text('populated 0\nfrozen 0')
    study.verify_resource_profile(tmp_path, expected)


def test_pipeline_does_not_wait_for_lingering_group_after_validation(tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(sys, 'argv', ['pipeline', '--validation-out', str(tmp_path / 'trial'),
                                    '--official-out', str(tmp_path / 'official')])
    original_read = Path.read_text

    def read(path, *args, **kwargs):
        if str(path) == '/sys/fs/cgroup/rcdkaggle.slice/cgroup.events':
            seen.append('quiet_check')
            return 'populated 1\nfrozen 0'
        return original_read(path, *args, **kwargs)

    def execute(command, **kwargs):
        if '--stage' in command:
            seen.append((command[command.index('--stage') + 1], '--require-kaggle-empty' in command))
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(Path, 'read_text', read)
    monkeypatch.setattr(campaign.subprocess, 'run', execute)
    monkeypatch.setattr(campaign, 'audit_stage', lambda root, stage, reps: {'stage': stage})
    campaign.main()
    assert seen == [('baseline_runtime_validation', False), ('baseline_campaign', False)]


@pytest.mark.parametrize('failure', [None, 'runner', 'audit'])
def test_official_only_skips_validation_and_cleans_up_on_failure(tmp_path, monkeypatch, capsys, failure):
    official = tmp_path / 'official'
    monkeypatch.setattr(sys, 'argv', ['pipeline', '--official-only', '--official-out', str(official),
                                    '--stop-on-operational-anomaly'])
    commands = []

    def execute(command, **kwargs):
        commands.append(command)
        if '--stage' in command and failure == 'runner':
            raise RuntimeError('runner failed')
        return SimpleNamespace(returncode=0)

    def audit(root, stage, repetitions):
        assert (root, stage, repetitions) == (official, 'baseline_campaign', 20)
        if failure == 'audit':
            raise RuntimeError('audit failed')
        return {'checked_runs': 280}

    monkeypatch.setattr(campaign.subprocess, 'run', execute)
    monkeypatch.setattr(campaign, 'audit_stage', audit)
    if failure:
        with pytest.raises(RuntimeError, match=f'{failure} failed'):
            campaign.main()
    else:
        campaign.main()
        assert json.loads((official / 'campaign_receipt.json').read_text())['checked_runs'] == 280
    assert len(commands) == 2
    assert commands[0][commands[0].index('--stage') + 1] == 'baseline_campaign'
    assert '--stop-on-operational-anomaly' in commands[0]
    assert commands[-1] == ['docker', 'stop', 'rcd-controller', 'rcd-ids', 'rcd-lab']
    assert ('EXP1_FRESH_BASELINE_280_COMPLETE' in capsys.readouterr().out) is (failure is None)


def test_stop_on_first_operational_rejection_does_not_retry(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, 'argv', ['study', '--stage', 'baseline_campaign', '--out', str(tmp_path),
                                    '--stop-on-operational-anomaly'])
    monkeypatch.setattr(study, 'prepare', lambda: None)
    monkeypatch.setattr(study, 'write_configs', lambda: [])
    monkeypatch.setattr(study, 'verify_host_policy', lambda *a: None)
    profile = {'cpu_partition': 'root', 'exclusive_cpus_effective': '2-7'}
    monkeypatch.setattr(study, 'verify_cpu_lock', lambda root:
                        (root / 'cpu_lock.json').write_text(json.dumps(profile)))
    monkeypatch.setattr(study, 'verify_resource_profile', lambda *a: None)
    images = json.loads((study.ROOT / 'experiments/exp1/image_manifest.json').read_text())['images']
    monkeypatch.setattr(study.subprocess, 'check_output', lambda *a, **kw:
                        json.dumps([{'Id': images[name]} for name in ('/rcd-controller', '/rcd-lab', '/rcd-ids')]))
    monkeypatch.setattr(study.subprocess, 'run', lambda *a, **kw: SimpleNamespace(returncode=0))
    monkeypatch.setattr(study, 'wait_until_cool', lambda *a: True)
    monkeypatch.setattr(study, 'platform_state', lambda: {})
    attempts = []

    def reject(case, env, rep, count, saturators, interval, parent, **kwargs):
        run = parent / f'{case}_{env}_r{rep}'
        run.mkdir(parents=True)
        (run / 'environment_invalid.json').write_text('{"reason":"temperature_limit"}')
        attempts.append(run)
        return run

    monkeypatch.setattr(study, 'run_one', reject)
    monkeypatch.setattr(study, 'exclude_block', lambda *a: tmp_path / 'excluded')
    study.main()
    assert len(attempts) == 1
    assert json.loads((tmp_path / 'pause_checkpoint.json').read_text())['reason'] == 'operational_anomaly'
    assert json.loads((tmp_path / 'manifest.json').read_text())['stop_on_operational_anomaly'] is True
