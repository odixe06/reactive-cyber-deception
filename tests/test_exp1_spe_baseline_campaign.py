from collections import Counter
import json

import pytest

from experiments.exp1_spe.baseline_campaign import make_plan


def test_plan_has_twenty_fresh_pairs_per_protocol():
    plan = make_plan()
    assert len(plan) == len(set(plan)) == 120
    assert Counter((proto, arm) for rep, proto, arm in plan) == {
        (proto, arm): 20 for proto in ('ssh', 'h2', 'mqtt') for arm in ('redirect', 'control')
    }
    assert {rep for rep, proto, arm in plan} == set(range(1, 21))


def test_plan_keeps_matched_pairs_adjacent_and_order_reproducible():
    plan = make_plan()
    assert plan == make_plan()
    for a, b in zip(plan[::2], plan[1::2]):
        assert a[:2] == b[:2]
        assert {a[2], b[2]} == {'control', 'redirect'}
    assert {a[2] for a in plan[::2]} == {'control', 'redirect'}


def test_operational_rejection_preserves_previous_block_and_excludes_entire_current_block(tmp_path, monkeypatch):
    from experiments.exp1_spe import baseline_campaign as campaign

    monkeypatch.setattr(campaign, 'ROOT', tmp_path)
    out = tmp_path / 'results/official/exp1_spe/cohort'
    previous = out / 'redirect/h2_r1'
    previous.mkdir(parents=True)
    (previous / 'meta.json').write_text('{}')
    for arm, proto in (('redirect', 'h2'), ('control', 'h2'), ('control', 'ssh')):
        path = out / arm / f'{proto}_r2'
        path.mkdir(parents=True)
        (path / 'meta.json').write_text('{}')
    campaign.quarantine_block(out, 2)
    assert (previous / 'meta.json').exists()
    assert not list(out.glob('*/h2_r2'))
    assert not (out / 'control/ssh_r2').exists()
    excluded = tmp_path / 'results/trial/exp1_spe/runtime_exclusions/cohort/block02'
    assert len(list(excluded.glob('*/*/meta.json'))) == 3


def test_continuation_keeps_original_order_and_only_eighteen_remaining_runs():
    plan = make_plan(18)
    assert plan == [task for task in make_plan() if task[0] >= 18]
    assert len(plan) == len(set(plan)) == 18
    assert set(Counter((proto, arm) for rep, proto, arm in plan).values()) == {3}


def test_worker_continuation_does_not_generate_earlier_repetitions(tmp_path, monkeypatch):
    from experiments.exp1_spe import run as worker

    calls = []
    monkeypatch.setattr(worker, 'pin_orchestration', lambda: None)
    monkeypatch.setattr(worker, 'run_one', lambda proto, rep, *args: calls.append((proto, rep)))
    monkeypatch.setattr('sys.argv', ['run', '--protos', 'h2', '--start-rep', '18', '--reps', '18', '--out', str(tmp_path)])
    worker.main()
    assert calls == [('h2', 18)]


def test_continuation_rejects_changed_measurement_source(tmp_path):
    from experiments.exp1_spe.baseline_campaign import digest, verify_parent_sources

    source = tmp_path / 'source/lab/exp1_tls.py'
    source.parent.mkdir(parents=True)
    source.write_text('original')
    (tmp_path / 'manifest.json').write_text(json.dumps({'source_hashes': {'lab/exp1_tls.py': digest(source)}}))
    with pytest.raises(RuntimeError, match='Measurement source changed'):
        verify_parent_sources(tmp_path, {'lab/exp1_tls.py': 'modified'})


def test_continuation_rejects_modified_parent_snapshot(tmp_path):
    from experiments.exp1_spe.baseline_campaign import verify_parent_sources

    source = tmp_path / 'source/lab/exp1_tls.py'
    source.parent.mkdir(parents=True)
    source.write_text('changed')
    (tmp_path / 'manifest.json').write_text(json.dumps({'source_hashes': {'lab/exp1_tls.py': 'original'}}))
    with pytest.raises(RuntimeError, match='Parent source snapshot changed'):
        verify_parent_sources(tmp_path, {'lab/exp1_tls.py': 'original'})


def continuation_profiles():
    previous = {'protocol': {}, 'resource_profile': {'cpu_partition': 'root',
                'irq_affinity': {'158': '0-1,8-15', '159': '0-15'}},
                'images': {}, 'kernel': 'kernel43', 'python': 'same-python',
                'boot_id': 'old-boot', 'measurement_limits': {'max_cpu_package_c': 98}}
    current = {**previous, 'boot_id': 'new-boot', 'resource_profile': {
               'cpu_partition': 'root', 'irq_affinity': {'158': '0-15', '159': '0-1,8-15'}}}
    return previous, current


def test_reboot_continuation_requires_explicit_opt_in():
    from experiments.exp1_spe.baseline_campaign import verify_continuation_profile

    previous, current = continuation_profiles()
    with pytest.raises(RuntimeError, match='boot_id'):
        verify_continuation_profile(previous, current)
    verify_continuation_profile(previous, current, allow_reboot=True)


@pytest.mark.parametrize('change', ['affinity', 'count', 'partition', 'kernel', 'images',
                                 'measurement_limits', 'protocol', 'python'])
def test_reboot_continuation_keeps_measurement_profile_frozen(change):
    from experiments.exp1_spe.baseline_campaign import verify_continuation_profile

    previous, current = continuation_profiles()
    if change == 'affinity':
        current['resource_profile']['irq_affinity']['158'] = '2-7'
    elif change == 'count':
        current['resource_profile']['irq_affinity']['160'] = '0-1,8-15'
    elif change == 'partition':
        current['resource_profile']['cpu_partition'] = 'member'
    else:
        current[change] = 'changed'
    with pytest.raises(RuntimeError, match='Continuation incompatible'):
        verify_continuation_profile(previous, current, allow_reboot=True)


def test_reboot_opt_in_does_not_allow_irq_drift_within_same_boot():
    from experiments.exp1_spe.baseline_campaign import verify_continuation_profile

    previous, current = continuation_profiles()
    current['boot_id'] = previous['boot_id']
    with pytest.raises(RuntimeError, match='resource_profile'):
        verify_continuation_profile(previous, current, allow_reboot=True)
