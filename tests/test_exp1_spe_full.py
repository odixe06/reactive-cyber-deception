from collections import Counter
from pathlib import Path

import pytest

from experiments.exp1_spe.full_campaign import PROTOCOL, make_plan, runner_command


@pytest.mark.parametrize('phase', ['preflight', 'pilot', 'campaign'])
def test_plan_size_pairs_and_balance(phase):
    plan = make_plan(phase)
    assert len(plan) == PROTOCOL['phases'][phase]['runs']
    for index in range(0, len(plan), 2):
        first, second = plan[index], plan[index + 1]
        assert first[:3] == second[:3] and {first[3], second[3]} == {'redirect', 'control'}
        if first[1] == 'a_suite':
            assert (first[3], second[3]) == ('redirect', 'control')
    cells = Counter((workload, branch) for _, workload, branch, arm in plan if arm == 'redirect')
    selected = PROTOCOL['phases'][phase]
    for (workload, branch), count in cells.items():
        assert count == (selected['suite_blocks'] if PROTOCOL['workloads'][workload]['suite'] else selected['primary_blocks'])
    assert len(cells) == len(PROTOCOL['workloads']) * len(PROTOCOL['branches'])


def test_continuation_keeps_order():
    full, tail = make_plan('campaign'), make_plan('campaign', 6)
    assert tail == [item for item in full if item[0] >= 6]
    assert {item[1] for item in tail} == {'primary_ssh', 'primary_h2', 'primary_mqtt'}


def test_branch_flags_reach_runner():
    out = Path('/x')
    full = runner_command(out, 1, 'primary_h2', 'full', 'redirect')
    assert full[full.index('--a-mode') + 1] == 'a' and '--honey-blob' in full
    assert full[full.index('--config') + 1] == 'experiments/exp1_spe/trial/proxy_fast/controller.yaml'
    no_o = runner_command(out, 1, 'primary_h2', 'noO', 'control')
    assert no_o[no_o.index('--config') + 1] == 'experiments/exp1_spe/trial/proxy/control.yaml'
    no_d = runner_command(out, 1, 'content_h2', 'noD', 'redirect')
    assert '--honey-blob' not in no_d and no_d[no_d.index('--script') + 1] == 'exp1_spe_content.py'
    no_a = runner_command(out, 1, 'primary_mqtt', 'noA', 'redirect')
    assert no_a[no_a.index('--a-mode') + 1] == 'noa'
    for branch in PROTOCOL['branches'].values():
        for arm in ('controller', 'control'):
            assert (Path(__file__).parents[1] / 'experiments/exp1_spe' / branch['config_dir'] / f'{arm}.yaml').is_file()
