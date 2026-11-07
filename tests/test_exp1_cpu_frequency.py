"""Check host policy boundary and rollback without touching real sysfs."""
import copy
import json

import pytest

from scripts import exp1_cpu_frequency as freq


@pytest.fixture(autouse=True)
def fake_clock(monkeypatch):
    now = [0.0]
    monkeypatch.setattr(freq.time, 'monotonic', lambda: now[0])
    monkeypatch.setattr(freq.time, 'sleep', lambda seconds: now.__setitem__(0, now[0] + seconds))


@pytest.fixture
def policies(tmp_path, monkeypatch):
    monkeypatch.setattr(freq, 'CPU', tmp_path)
    before = {'boot_id': 'test', 'profile': 'performance', 'no_turbo': '0', 'policies': {}}
    for cpu in range(16):
        before['policies'][str(cpu)] = {
            'scaling_driver': 'intel_pstate', 'scaling_governor': 'powersave',
            'energy_performance_preference': 'balance_performance',
            'scaling_min_freq': '400000', 'scaling_max_freq': '4500000',
            'related_cpus': str(cpu), 'affected_cpus': str(cpu)}
        sibling = tmp_path / f'cpu{cpu}/topology/thread_siblings_list'
        sibling.parent.mkdir(parents=True)
        sibling.write_text(f'{cpu//2*2}-{cpu//2*2+1}')
    return before


@pytest.mark.parametrize('maximum_khz',[3400000,3600000,4000000])
def test_cap_changes_only_reserved_maximums(policies,maximum_khz):
    after = freq.target(policies,maximum_khz)
    for cpu in range(16):
        expected = copy.deepcopy(policies['policies'][str(cpu)])
        if cpu in freq.LAB:
            expected['scaling_max_freq'] = str(maximum_khz)
        assert after['policies'][str(cpu)] == expected
    assert after['profile'] == policies['profile']
    assert after['no_turbo'] == policies['no_turbo']


@pytest.mark.parametrize('field', ['related_cpus', 'affected_cpus'])
def test_rejects_shared_policy_touching_host(policies, field):
    policies['policies']['2'][field] = '0-3'
    with pytest.raises(RuntimeError, match='boundary'):
        freq.target(policies)


def test_rejects_physical_sibling_outside_lab(policies, tmp_path):
    (tmp_path / 'cpu2/topology/thread_siblings_list').write_text('0,2')
    with pytest.raises(RuntimeError, match='boundary'):
        freq.target(policies)


def test_rejects_frequency_below_current_minimum(policies):
    policies['policies']['2']['scaling_min_freq'] = '4200000'
    with pytest.raises(RuntimeError, match='bounds'):
        freq.target(policies)


def test_partial_write_failure_restores_original_maximums(policies, monkeypatch):
    after = freq.target(policies)
    calls = []

    def fail(values):
        calls.append(values)
        if len(calls) == 1:
            raise OSError('simulated sysfs write failure')

    monkeypatch.setattr(freq, 'set_maximum', fail)
    monkeypatch.setattr(freq, 'snapshot', lambda: policies)
    with pytest.raises(OSError, match='simulated'):
        freq.change(policies, after)
    assert calls == [after, policies]


def test_unexpected_policy_change_triggers_rollback(policies, monkeypatch):
    after = freq.target(policies)
    changed = copy.deepcopy(after)
    changed['policies']['0']['scaling_max_freq'] = '4200000'
    calls = []
    restored = copy.deepcopy(policies)
    restored['policies']['0'] = changed['policies']['0']
    snapshots = iter([changed])
    monkeypatch.setattr(freq, 'snapshot', lambda: next(snapshots, restored))
    monkeypatch.setattr(freq, 'set_maximum', lambda value: calls.append(value))
    with pytest.raises(RuntimeError, match='readback'):
        freq.change(policies, after)
    assert calls == [after, policies]


def test_non_root_apply_refused_before_any_mutation(policies, monkeypatch):
    monkeypatch.setattr(freq, 'snapshot', lambda: policies)
    monkeypatch.setattr(freq.os, 'geteuid', lambda: 1000)
    monkeypatch.setattr('sys.argv', ['exp1_cpu_frequency.py', 'apply'])
    monkeypatch.setattr(freq, 'require_idle_lock', lambda: pytest.fail('must refuse first'))
    with pytest.raises(SystemExit, match='Root required'):
        freq.main()


def test_readback_failure_identifies_exact_cpu_and_values(policies, monkeypatch):
    after = freq.target(policies)
    observed = copy.deepcopy(after)
    observed['policies']['4']['scaling_max_freq'] = '4200000'
    writes = []
    monkeypatch.setattr(freq, 'set_maximum', lambda values: writes.append(values))
    monkeypatch.setattr(freq, 'snapshot', lambda: observed if writes[-1] == after else policies)
    with pytest.raises(RuntimeError) as error:
        freq.change(policies, after)
    assert 'policies.4.scaling_max_freq' in str(error.value)
    assert '4000000' in str(error.value) and '4200000' in str(error.value)


def test_probe_captures_mismatch_then_restores_and_clears_stale_state(policies, tmp_path, monkeypatch):
    state = tmp_path / 'snapshot.json'
    state.write_text('preserved original')
    monkeypatch.setattr(freq, 'STATE', state)
    monkeypatch.setattr(freq, 'load_saved', lambda: {'before': policies})
    expected = freq.target(policies)
    observed = copy.deepcopy(expected)
    observed['policies']['4']['scaling_max_freq'] = '4200000'
    snapshots = iter([observed, observed, policies])
    monkeypatch.setattr(freq, 'snapshot', lambda: next(snapshots))
    monkeypatch.setattr(freq.time, 'sleep', lambda _: None)
    writes = []
    monkeypatch.setattr(freq, 'set_maximum', lambda values: writes.append(values))
    freq.probe(policies)
    assert writes == [expected, policies]
    assert not state.exists()
    receipt = json.loads(next(tmp_path.glob('rcd-exp1-cpu-frequency-probe-*.json')).read_text())
    assert receipt['immediate_diff']['policies.4.scaling_max_freq']['actual'] == '4200000'
    assert receipt['restore_diff'] == {} and receipt['workload_started'] is False


def test_probe_keeps_snapshot_when_restore_does_not_match(policies, tmp_path, monkeypatch):
    state = tmp_path / 'snapshot.json'
    state.write_text('preserved original')
    monkeypatch.setattr(freq, 'STATE', state)
    monkeypatch.setattr(freq, 'load_saved', lambda: {'before': policies})
    expected = freq.target(policies)
    monkeypatch.setattr(freq, 'snapshot', lambda: expected)
    monkeypatch.setattr(freq.time, 'sleep', lambda _: None)
    monkeypatch.setattr(freq, 'set_maximum', lambda _: None)
    with pytest.raises(RuntimeError, match='snapshot retained'):
        freq.probe(policies)
    assert state.read_text() == 'preserved original'


def test_rollback_readback_failure_is_explicit(policies, monkeypatch):
    expected = freq.target(policies)
    observed = copy.deepcopy(expected)
    observed['policies']['4']['scaling_max_freq'] = '4200000'
    monkeypatch.setattr(freq, 'snapshot', lambda: observed)
    monkeypatch.setattr(freq, 'set_maximum', lambda _: None)
    with pytest.raises(RuntimeError, match='Rollback readback failed'):
        freq.change(policies, expected)


def test_delayed_cpu2_cpu3_readback_converges_without_false_rollback(policies, monkeypatch):
    expected = freq.target(policies)
    immediate = copy.deepcopy(expected)
    for cpu in ('2', '3'):
        immediate['policies'][cpu]['scaling_max_freq'] = '4500000'
    writes, reads = [], []

    def read():
        if writes[-1] == policies:
            return policies
        reads.append(True)
        return immediate if len(reads) == 1 else expected

    monkeypatch.setattr(freq, 'set_maximum', lambda values: writes.append(values))
    monkeypatch.setattr(freq, 'snapshot', read)
    freq.change(policies, expected)
    assert writes == [expected]
    assert len(reads) >= 2


def test_readback_must_remain_stable_after_transient_match(policies, monkeypatch):
    expected = freq.target(policies)
    old = copy.deepcopy(expected)
    old['policies']['2']['scaling_max_freq'] = '4500000'
    snapshots = iter([expected, old])
    monkeypatch.setattr(freq, 'snapshot', lambda: next(snapshots, expected))
    freq.wait_for_readback(expected)
    assert freq.time.monotonic() >= .35


def test_persistent_mismatch_times_out_within_bounded_wait(policies, monkeypatch):
    expected = freq.target(policies)
    monkeypatch.setattr(freq, 'snapshot', lambda: policies)
    with pytest.raises(RuntimeError, match='within 2s'):
        freq.wait_for_readback(expected)
    assert 2 <= freq.time.monotonic() < 2.1


@pytest.mark.parametrize('maximum_khz',[3400000,3600000,3900000])
def test_retarget_preserves_original_snapshot_and_touches_only_lab(policies,tmp_path,monkeypatch,maximum_khz):
    before=freq.target(policies)
    saved={'before':copy.deepcopy(policies),'applied':before}
    state=tmp_path/'state.json';state.write_text(json.dumps(saved))
    monkeypatch.setattr(freq,'STATE',state)
    monkeypatch.setattr(freq,'load_saved',lambda:saved)
    calls=[];monkeypatch.setattr(freq,'change',lambda a,b:calls.append((a,b)))
    freq.retarget(before,maximum_khz)
    result=json.loads(state.read_text())
    assert result['before']==policies
    assert result['applied']['policies']['2']['scaling_max_freq']==str(maximum_khz)
    assert result['applied']['policies']['0']==policies['policies']['0']
    assert calls[0][0]==before and calls[0][1]==result['applied']


def test_retarget_rolls_back_if_atomic_snapshot_commit_fails(policies,tmp_path,monkeypatch):
    before=freq.target(policies);saved={'before':policies,'applied':before}
    state=tmp_path/'state.json';state.write_text(json.dumps(saved))
    monkeypatch.setattr(freq,'STATE',state);monkeypatch.setattr(freq,'load_saved',lambda:saved)
    calls=[];monkeypatch.setattr(freq,'change',lambda a,b:calls.append((a,b)))
    def fail(*_):raise OSError('simulated commit failure')
    monkeypatch.setattr(freq.os,'replace',fail)
    with pytest.raises(OSError,match='commit'):
        freq.retarget(before,3900000)
    assert len(calls)==2 and calls[1]==(calls[0][1],before)
    assert json.loads(state.read_text())==saved
    assert not list(tmp_path.glob('*.tmp'))


def test_plan_accepts_3400_without_writing_host_policy(policies, monkeypatch, capsys):
    monkeypatch.setattr(freq, 'snapshot', lambda: policies)
    monkeypatch.setattr('sys.argv', ['exp1_cpu_frequency.py', 'plan', '--max-mhz', '3400'])
    monkeypatch.setattr(freq, 'set_maximum', lambda *_: pytest.fail('plan must stay read-only'))
    freq.main()
    plan = json.loads(capsys.readouterr().out)
    assert plan['read_only'] is True
    assert plan['writes'] == {f'cpu{n}/cpufreq/scaling_max_freq': ['4500000', '3400000']
                              for n in range(2, 8)}
