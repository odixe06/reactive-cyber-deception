from collections import Counter

from experiments.exp1_spe.pilot_d_h2_campaign import command_for, ledger_checks, make_plan


def test_application_pilot_pairs_each_branch_with_own_control_without_trial_import():
    plan = make_plan()
    assert plan == make_plan() and len(plan) == len(set(plan)) == 12
    assert Counter((branch, arm) for _, branch, arm in plan) == {
        (branch, arm): 2 for branch in ('b1', 'f', 'f_d') for arm in ('redirect', 'control')}
    for first, second in zip(plan[::2], plan[1::2]):
        assert first[:2] == second[:2]
        assert {first[2], second[2]} == {'redirect', 'control'}


def test_D_only_changes_overlay_and_uses_same_F_workload_and_config(tmp_path):
    for arm in ('redirect', 'control'):
        f = command_for(tmp_path, 1, 'f', arm)
        d = command_for(tmp_path, 1, 'f_d', arm)
        assert d[-1] == '--honey-blob'
        f[f.index('--out') + 1] = d[d.index('--out') + 1]
        assert f == d[:-1]
        b1 = command_for(tmp_path, 1, 'b1', arm)
        assert b1[b1.index('--script') + 1] == 'exp1_spe_content_b1.py'


def test_empty_ledger_cannot_pass_even_with_no_recorded_failure():
    report = {'attempted': 0, 'missing_terminal': 0, 'unexpected_terminal': 0, 'duplicate_attempts': 0,
              'duplicate_terminal': 0, 'request_time_mismatches': 0, 'request_ids_increasing': True,
              'failed': 0, 'successful_sizes': []}
    checks = ledger_checks(report)
    assert not checks['nonempty'] and not checks['correct_sizes']
