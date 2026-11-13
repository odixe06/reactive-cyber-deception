from collections import Counter

import pytest

from experiments.exp1_spe import pilot_f_campaign as pilot


def test_pilot_is_fresh_balanced_and_keeps_own_control_adjacent():
    plan = pilot.make_plan()
    assert plan == pilot.make_plan()
    assert len(plan) == len(set(plan)) == 24
    assert Counter((proto, branch, arm) for _, proto, branch, arm in plan) == {
        (proto, branch, arm): 2 for proto in ('ssh', 'h2', 'mqtt')
        for branch in ('b1', 'f') for arm in ('redirect', 'control')}
    for first, second in zip(plan[::2], plan[1::2]):
        assert first[:3] == second[:3]
        assert {first[3], second[3]} == {'redirect', 'control'}
    assert {first[3] for first in plan[::2]} == {'redirect', 'control'}


@pytest.mark.parametrize('branch,script,config', [
    ('b1', 'exp1_tls.py', 'baseline'), ('f', 'exp1_tls_proxy.py', 'trial/proxy_fast')])
def test_pilot_compares_same_workload_with_branch_specific_matched_control(tmp_path, branch, script, config):
    for arm in ('redirect', 'control'):
        command = pilot.command_for(tmp_path, 2, 'h2', branch, arm)
        assert command[command.index('--script') + 1] == script
        assert command[command.index('--h2-streams') + 1] == '16'
        assert command[command.index('--h2-max-requests') + 1] == '100000'
        assert '--duplex-rate' in command and '--mqtt-criu-compat' in command
        filename = 'controller' if arm == 'redirect' else 'control'
        assert command[command.index('--config') + 1] == f'experiments/exp1_spe/{config}/{filename}.yaml'
        assert command[command.index('--out') + 1] == str(tmp_path / branch / arm)


def test_failed_handover_or_missing_metric_is_never_screening_success():
    checks = pilot.candidate_checks({'proto': 'h2', 'migration_ok': False,
                                    'session_continues': False, 'rst_seen_by_attacker': 0}, {})
    assert checks['no_rst']
    assert not any(value for key, value in checks.items() if key != 'no_rst')


def test_screening_does_not_hide_rtt_decrease_or_corrected_overlap():
    row = {'proto': 'h2', 'migration_ok': True, 'session_continues': True,
           'rst_seen_by_attacker': 0, 'd_rtt_ms': -36, 'd_th_pct': 0, 'retrans_pct': 0}
    wire = {'redirect': {'post': 1448}, 'control': {'post': 1448}, 'retrans_redirect': {'pct': 0.21}}
    checks = pilot.candidate_checks(row, wire)
    assert checks['signed_delta_rtt_le_3ms'] and checks['modal_segment_matches_control']
    assert not checks['abs_delta_rtt_le_3ms'] and not checks['overlap_lt_0_2pct']


def test_official_or_existing_raw_rejected_without_overwrite(tmp_path, monkeypatch):
    monkeypatch.setattr(pilot, 'ROOT', tmp_path)
    official = tmp_path / 'results/official/exp1_spe/untouched'
    with pytest.raises(RuntimeError, match='under results/trial'):
        pilot.require_fresh_output(official)
    assert not official.exists()
    trial = tmp_path / 'results/trial/exp1_spe/pilot'
    trial.mkdir(parents=True)
    raw = trial / 'manifest.json'
    raw.write_text('preserve')
    with pytest.raises(RuntimeError, match='Fresh root'):
        pilot.require_fresh_output(trial)
    assert raw.read_text() == 'preserve'


def test_rejected_host_policy_starts_no_workload(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(pilot, 'ROOT', tmp_path)
    monkeypatch.setattr(pilot.os, 'sched_setaffinity', lambda *args: None)
    def reject(*args):
        raise RuntimeError('host policy drift')
    monkeypatch.setattr(pilot, 'verify_host_policy', reject)
    monkeypatch.setattr(pilot.subprocess, 'run', lambda *args, **kwargs: pytest.fail('workload started'))
    with pytest.raises(RuntimeError, match='host policy drift'):
        pilot.main(tmp_path / 'results/trial/exp1_spe/fresh')
