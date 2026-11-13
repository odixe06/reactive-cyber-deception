from collections import Counter

import pytest

from experiments.exp1_spe.ssh_content_campaign import command_for, make_plan


@pytest.mark.parametrize('phase,count,reps,branches', [
    ('preflight', 2, 1, ('f_d',)), ('pilot', 12, 2, ('b1', 'f', 'f_d'))])
def test_preflight_and_fresh_pilot_are_distinct_balanced_plans(phase, count, reps, branches):
    plan = make_plan(phase)
    assert len(plan) == len(set(plan)) == count and plan == make_plan(phase)
    assert Counter((branch, arm) for _, branch, arm in plan) == {
        (branch, arm): reps for branch in branches for arm in ('redirect', 'control')}
    for first, second in zip(plan[::2], plan[1::2]):
        assert first[:2] == second[:2]
        assert {first[2], second[2]} == {'control', 'redirect'}


def test_D_only_adds_overlay_to_identical_ssh_client_and_matched_config(tmp_path):
    for arm in ('redirect', 'control'):
        f, d = (command_for(tmp_path, 1, branch, arm) for branch in ('f', 'f_d'))
        f[f.index('--out') + 1] = d[d.index('--out') + 1]
        assert d[-1] == '--honey-blob' and f == d[:-1]
        assert f[f.index('--protos') + 1] == 'ssh'
        assert f[f.index('--script') + 1] == 'exp1_spe_ssh_content.py'
