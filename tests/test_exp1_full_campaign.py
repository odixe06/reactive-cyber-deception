import json
import sys
from types import SimpleNamespace

import pytest

from experiments.exp1 import full_campaign as pipeline
from experiments.exp1.run import tasks


@pytest.mark.parametrize('rep', range(1, 21))
def test_full_matches_baseline_order_workloads_and_controls(rep):
    baseline = tasks('baseline_campaign', rep)
    full = tasks('full_campaign', rep)
    assert len(full) == 14
    assert full == [(arm.replace('baseline', 'full'), *rest) for arm, *rest in baseline]
    assert tasks('full_runtime_validation', rep) == full
    assert all(('full_control', *task[1:]) in full for task in full if task[0] == 'full')


@pytest.mark.parametrize('failure', [None, 'validation_runner', 'validation_audit', 'official_audit'])
def test_pipeline_gates_official_and_always_cleans_up(tmp_path, monkeypatch, capsys, failure):
    validation, official = tmp_path / 'validation', tmp_path / 'official'
    monkeypatch.setattr(sys, 'argv', ['full', '--validation-out', str(validation), '--official-out', str(official)])
    monkeypatch.setattr(pipeline, 'verify_prerequisites', lambda: None)
    commands = []

    def execute(command, **kwargs):
        commands.append(command)
        if '--stage' in command and failure == 'validation_runner':
            raise RuntimeError('validation runner failed')
        return SimpleNamespace(returncode=0)

    def audit(root, stage, repetitions):
        assert repetitions == (1 if stage == 'full_runtime_validation' else 20)
        if failure == ('validation_audit' if stage == 'full_runtime_validation' else 'official_audit'):
            raise RuntimeError('audit failed')
        return {'checked_runs': 14 * repetitions}

    monkeypatch.setattr(pipeline.subprocess, 'run', execute)
    monkeypatch.setattr(pipeline, 'audit_full_stage', audit)
    if failure:
        with pytest.raises(RuntimeError):
            pipeline.main()
    else:
        pipeline.main()
        assert json.loads((official / 'campaign_receipt.json').read_text())['checked_runs'] == 280
    stages = [c[c.index('--stage') + 1] for c in commands if '--stage' in c]
    assert stages == (['full_runtime_validation'] if failure and failure.startswith('validation')
                      else ['full_runtime_validation', 'full_campaign'])
    assert all('--stop-on-operational-anomaly' in c for c in commands if '--stage' in c)
    assert commands[-1] == ['docker', 'stop', 'rcd-controller', 'rcd-ids', 'rcd-lab']
    assert ('EXP1_FRESH_FULL_280_COMPLETE' in capsys.readouterr().out) is (failure is None)


def test_full_audit_rejects_unknown_daq_even_when_method_also_failed(tmp_path, monkeypatch):
    monkeypatch.setattr(pipeline, 'audit_stage', lambda *a: {})
    monkeypatch.setattr(pipeline, 'tasks', lambda *a: [('full', 'one', 'sat', False)])
    monkeypatch.setattr(pipeline, 'audit_run', lambda *a: [])
    monkeypatch.setattr(pipeline, 'run_metrics', lambda *a: {
        'daq_counters_known': False, 'daq_dropped': None, 'handover_route_success_all': False})
    (tmp_path / 'manifest.json').write_text('{}')
    run = tmp_path / 'full/one_sat_r1'
    run.mkdir(parents=True)
    (run / 'integrity_run.json').write_text('[]')
    with pytest.raises(RuntimeError, match='DAQ evidence failed'):
        pipeline.audit_full_stage(tmp_path, 'full_runtime_validation', 1)
