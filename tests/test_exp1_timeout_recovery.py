import json
import subprocess
import pytest

from rcd.netexp import run_exp1
from experiments.exp1.study import config
from experiments.exp1.run import tasks
from experiments.exp1.resources import verify_startup

class Monitor:
    def __init__(self, *args):
        from threading import Event
        self.stop = Event()

    def start(self):
        pass

    def join(self, timeout=None):
        pass


def test_timeout_preserves_failed_observation_and_uses_container_deadline(tmp_path, monkeypatch):
    monkeypatch.setattr(run_exp1, 'ROOT', tmp_path)
    monkeypatch.setattr(run_exp1, 'HostMonitor', Monitor)
    monkeypatch.setattr(run_exp1, 'start_stack', lambda *a: True)
    commands = []

    def shell(cmd, *args, **kwargs):
        commands.append((cmd, kwargs))
        if '/work/lab/exp1.py' in cmd:
            run = tmp_path / 'baseline/one_sat_r1'
            (run / 'rtt_a1.csv').write_text('i,t_send,rtt_ms,reply\n1,100,5000,ok\n')
            return subprocess.CompletedProcess(cmd, 124, 'partial stdout', 'timeout')
        return subprocess.CompletedProcess(cmd, 0, '', '')

    monkeypatch.setattr(run_exp1, 'sh', shell)
    run = run_exp1.run_one('one', 'sat', 1, 250, 30, .015, tmp_path / 'baseline',
                          sat_mode='paced', sat_payload=56, capture_snaplen=0)
    assert (run / 'meta.json').is_file(), 'timeout lost planned denominator and run metadata'
    meta = json.loads((run / 'meta.json').read_text())
    assert meta['count'] == 250 and meta['saturators'] == 30
    assert meta['completed'] is False and meta['metadata_origin'] == 'timeout_recovery'
    outcome = json.loads((run / 'outcome.json').read_text())
    assert outcome['returncode'] == 124 and outcome['timed_out']
    assert not outcome['completed']
    assert 'partial stdout' in (run / 'lab_stdout.txt').read_text()
    assert 'timeout --verbose --signal=INT --kill-after=10s 1200s python3' in commands[0][0]
    assert commands[0][1]['timeout'] > 1210


def test_kill_after_deadline_is_retained_but_unexplained_sigkill_is_not(tmp_path):
    (tmp_path / 'rtt_a1.csv').write_text('partial')
    invocation = dict(case='one', count=250, saturators=30)
    outcome = run_exp1.record_outcome(tmp_path, 137, invocation)
    assert not outcome['timed_out'] and not (tmp_path / 'meta.json').exists()
    outcome = run_exp1.record_outcome(tmp_path, 137, invocation, timed_out=True)
    assert outcome['timed_out'] and json.loads((tmp_path / 'meta.json').read_text())['completed'] is False


def test_timeout_before_workload_has_no_synthetic_metadata(tmp_path):
    outcome = run_exp1.record_outcome(tmp_path, 124, dict(case='one', count=250))
    assert outcome['timed_out'] and not (tmp_path / 'meta.json').exists()


def test_success_keeps_original_metadata(tmp_path):
    body = json.dumps(dict(case='one', count=250, finished=100))
    (tmp_path / 'meta.json').write_text(body)
    outcome = run_exp1.record_outcome(tmp_path, 0, {})
    assert outcome['completed'] and not outcome['timed_out']
    assert (tmp_path / 'meta.json').read_text() == body


def test_non_timeout_missing_metadata_remains_a_harness_failure(tmp_path, monkeypatch):
    monkeypatch.setattr(run_exp1, 'ROOT', tmp_path)
    monkeypatch.setattr(run_exp1, 'HostMonitor', Monitor)
    monkeypatch.setattr(run_exp1, 'start_stack', lambda *a: True)
    monkeypatch.setattr(run_exp1, 'sh', lambda cmd, *a, **kw: subprocess.CompletedProcess(cmd, 1, '', 'setup failed'))
    run = run_exp1.run_one('one', 'nosat', 1, 250, 30, .015, tmp_path / 'baseline')
    assert not (run / 'meta.json').exists()
    outcome = json.loads((run / 'outcome.json').read_text())
    assert outcome['returncode'] == 1 and not outcome['completed']


def test_final_transport_group_switches_metadata_and_clock_together():
    full = config('full', 'one')
    assert full['preserve_transport_metadata'] and full['ts_wallclock']
    groups = {'without_transport': ('preserve_transport_metadata', 'ts_wallclock'),
              'without_handover': ('handover_integrity',),
              'without_isolation': ('icmp_flow_cache',)}
    for arm, disabled in groups.items():
        variant = config(arm, 'one')
        changed = {k for k in full if full[k] != variant[k]}
        assert changed == set(disabled)
        assert all(variant[k] is False for k in disabled)
    assert 'ts_wallclock' not in config('baseline', 'one')


def test_baseline_diagnosis_preserves_original_engine_and_locked_workloads():
    plan = tasks('baseline_diagnosis', 1)
    assert plan == [('baseline', 'one', 'nosat', False),
                    ('baseline_control', 'one', 'sat', False),
                    ('baseline_control', 'two', 'sat', False)]
    assert all('preserve_transport_metadata' not in config(arm, case) for arm,case,_,_ in plan)


def test_logging_diagnosis_repeats_same_no_redirect_workload():
    assert all(tasks('baseline_logging_diagnosis', rep) == [('baseline_control', 'one', 'sat', False)]
               for rep in range(1,5))
    assert config('baseline_control', 'one')['react'] is False


def test_warning_runtime_validation_keeps_every_baseline_scenario_and_control():
    plan = tasks('baseline_runtime_validation', 1)
    assert plan == tasks('baseline_campaign', 1)
    assert len(plan) == 14
    assert all(('baseline_control', *t[1:]) in plan for t in plan if t[0] == 'baseline')


def test_bad_preflight_prevents_workload_and_preserves_error(tmp_path, monkeypatch):
    monkeypatch.setattr(run_exp1, 'ROOT', tmp_path)
    monkeypatch.setattr(run_exp1, 'start_stack', lambda *a: True)
    commands = []
    monkeypatch.setattr(run_exp1, 'sh', lambda cmd, *a, **kw:
                        commands.append(cmd) or subprocess.CompletedProcess(cmd, 0, '', ''))

    def reject(run):
        raise RuntimeError('wrong controller command before workload')

    run = run_exp1.run_one('one', 'sat', 1, 250, 30, .015, tmp_path/'baseline', preflight=reject)
    assert not any('/work/lab/exp1.py' in cmd for cmd in commands)
    assert 'wrong controller command' in (run/'startup_error.txt').read_text()
    assert not (run/'meta.json').exists()
    assert json.loads((run/'outcome.json').read_text())['completed'] is False


@pytest.mark.parametrize('fault', ['command', 'stopped_service'])
def test_startup_rejects_wrong_command_or_stopped_service_with_correct_resources(tmp_path, monkeypatch, fault):
    command = ['ryu-manager','--default-log-level','30','--ofp-tcp-listen-port','6653','rcd_controller.author_baseline']
    records = [{'Name':name,'Image':name,'HostConfig':{'CpusetCpus':cpus,'Memory':memory,'MemorySwap':memory},
                'State':{'Running':True},'Config':{'Cmd':command if name=='/rcd-controller' else ['service']}}
               for name,cpus,memory in [('/rcd-controller','2',2*2**30),('/rcd-lab','4-7',6*2**30),('/rcd-ids','4-7',2**30)]]
    if fault == 'command':
        records[0]['Config']['Cmd'] = ['ryu-manager','rcd_controller.app']
    else:
        records[-1]['State']['Running'] = False
    monkeypatch.setattr('experiments.exp1.resources.subprocess.check_output', lambda *a,**kw: json.dumps(records))
    with pytest.raises(RuntimeError, match='startup differs'):
        verify_startup(tmp_path,{r['Name']:r['Image'] for r in records},command)
    assert (tmp_path/'allocation_before_workload.json').exists()
    assert (tmp_path/'startup.json').exists()

