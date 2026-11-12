import json
import sys
from types import SimpleNamespace

import pytest

from experiments.exp1 import ablation_campaign as pipeline
from experiments.exp1.run import tasks
from experiments.exp1.study import config, control_for


def test_ablation_cohort_has_same_case_fresh_reference_and_controls():
    arms = {'full', 'without_transport', 'without_handover', 'without_isolation',
            'full_control', 'reactive_control'}
    for rep in range(1, 21):
        plan = tasks('ablation_campaign', rep)
        assert len(plan) == len(set(plan)) == 42
        assert {t[0] for t in plan} == arms
        for arm in arms:
            assert len([t for t in plan if t[0] == arm]) == 7
        for arm, case, env, probe in plan:
            assert ('full', case, env, probe) in plan
            if not arm.endswith('_control'):
                assert (control_for(arm), case, env, probe) in plan
        for offset in range(0, 42, 6):
            block = plan[offset:offset+6]
            assert len({t[1:] for t in block}) == 1
            assert {t[0] for t in block} == arms


def test_grouped_ablations_disable_only_intended_module():
    reference = config('full', 'seq')
    expected = {'without_transport': {'preserve_transport_metadata', 'ts_wallclock'},
                'without_handover': {'handover_integrity'},
                'without_isolation': {'icmp_flow_cache'}}
    for arm, fields in expected.items():
        candidate = config(arm, 'seq')
        assert {key for key in candidate if candidate[key] != reference[key]} == fields
        assert all(candidate[key] is False for key in fields)


@pytest.mark.parametrize('failure', [None, 'runner', 'audit'])
def test_ablation_pipeline_gates_marker_and_cleans_up(tmp_path, monkeypatch, capsys, failure):
    monkeypatch.setattr(sys, 'argv', ['ablation', '--out', str(tmp_path)])
    monkeypatch.setattr(pipeline, 'verify_prerequisites', lambda: None)
    commands = []

    def execute(command, **kwargs):
        commands.append(command)
        if '--stage' in command and failure == 'runner':
            raise RuntimeError('runner failed')
        return SimpleNamespace(returncode=0)

    def audit(root, stage, repetitions):
        assert (root, stage, repetitions) == (tmp_path, 'ablation_campaign', 20)
        if failure == 'audit':
            raise RuntimeError('audit failed')
        return {'checked_runs': 840}

    monkeypatch.setattr(pipeline.subprocess, 'run', execute)
    monkeypatch.setattr(pipeline, 'audit_full_stage', audit)
    if failure:
        with pytest.raises(RuntimeError):
            pipeline.main()
    else:
        pipeline.main()
        assert json.loads((tmp_path / 'campaign_receipt.json').read_text())['checked_runs'] == 840
    assert '--stop-on-operational-anomaly' in commands[0]
    assert commands[-1] == ['docker', 'stop', 'rcd-controller', 'rcd-ids', 'rcd-lab']
    assert ('EXP1_GROUPED_ABLATIONS_840_COMPLETE' in capsys.readouterr().out) is (failure is None)
