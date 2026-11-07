import json
from types import SimpleNamespace

import pytest

from experiments.exp1 import run as study
from rcd.netexp import measurement_guard as guard
from rcd.netexp import run_exp1


@pytest.mark.parametrize('value,rejected', [('90000', False), ('91000', True)])
def test_only_temperature_above_frozen_limit_rejected(tmp_path, value, rejected):
    sensor=tmp_path/'sensor'; sensor.write_text(value)
    assert guard.check_temperature(tmp_path,sensor,90,'workload') is rejected
    assert (tmp_path/'environment_invalid.json').exists() is rejected


def test_missing_sensor_fails_closed(tmp_path):
    assert guard.check_temperature(tmp_path,tmp_path/'missing',90,'workload')
    assert json.loads((tmp_path/'environment_invalid.json').read_text())['reason']=='temperature_sensor_unavailable'


def test_cooling_dwell_resets_after_new_hot_sample(tmp_path, monkeypatch):
    clock=iter(range(10)); values=iter([79000,79000,81000,79000,79000,79000])
    sensor=SimpleNamespace(read_text=lambda: str(next(values)))
    monkeypatch.setattr(guard.time,'monotonic',lambda: next(clock))
    monkeypatch.setattr(guard.time,'sleep',lambda _: None)
    limits={'resume_cpu_package_c':80,'cool_stable_seconds':2,'cool_timeout_seconds':100}
    receipt=tmp_path/'wait.json'
    assert guard.wait_until_cool(sensor,limits,receipt)
    assert json.loads(receipt.read_text())['stable_s']==2
    assert json.loads(receipt.read_text())['elapsed_s']==6


def test_hot_machine_wait_is_bounded(tmp_path, monkeypatch):
    clock=iter(range(10)); sensor=SimpleNamespace(read_text=lambda: '99000')
    monkeypatch.setattr(guard.time,'monotonic',lambda: next(clock))
    monkeypatch.setattr(guard.time,'sleep',lambda _: None)
    limits={'resume_cpu_package_c':80,'cool_stable_seconds':2,'cool_timeout_seconds':3}
    assert not guard.wait_until_cool(sensor,limits,tmp_path/'wait.json')
    assert json.loads((tmp_path/'wait.json').read_text())['status']=='expired'


def test_hot_start_sends_no_workload(tmp_path, monkeypatch):
    sensor=tmp_path/'sensor'; sensor.write_text('91000')
    monkeypatch.setattr(run_exp1,'ROOT',tmp_path)
    monkeypatch.setattr(run_exp1,'start_stack',lambda *_: True)
    monkeypatch.setattr(run_exp1,'cpu_package_temperature_sensor',lambda: sensor)
    calls=[]
    monkeypatch.setattr(run_exp1,'sh',lambda cmd,*a,**kw: calls.append(cmd))
    run=run_exp1.run_one('one','nosat',1,250,30,.015,tmp_path/'baseline',temperature_limit_c=90)
    assert not any('/work/lab/exp1.py' in call for call in calls)
    outcome=json.loads((run/'outcome.json').read_text())
    assert not outcome['completed'] and outcome['invalid_environment']
    assert not (run/'meta.json').exists()


def test_overheat_stops_whole_lab_not_just_docker_exec(tmp_path, monkeypatch):
    sensor=tmp_path/'sensor'; sensor.write_text('91000')
    monkeypatch.setattr(run_exp1,'cpu_package_temperature_sensor',lambda: sensor)
    monkeypatch.setattr(run_exp1.psutil,'cpu_percent',lambda percpu=False: [0]*16 if percpu else 0)
    monkeypatch.setattr(run_exp1.psutil,'virtual_memory',lambda: SimpleNamespace(total=16*2**30,available=8*2**30))
    monkeypatch.setattr(run_exp1.psutil,'swap_memory',lambda: SimpleNamespace(sout=0))
    killed=[]
    monkeypatch.setattr(run_exp1.subprocess,'run',lambda cmd,**kw: killed.append(cmd))
    monitor=run_exp1.HostMonitor(tmp_path/'host_samples.csv',temperature_limit_c=90)
    waits=iter([False,True]); monitor.stop=SimpleNamespace(wait=lambda _: next(waits))
    monitor.run()
    assert killed==[['docker','kill','rcd-lab']]
    assert json.loads((tmp_path/'environment_invalid.json').read_text())['phase']=='workload'


def test_exit_zero_with_metadata_still_excluded_after_overheat(tmp_path):
    (tmp_path/'meta.json').write_text('{}')
    (tmp_path/'environment_invalid.json').write_text('{}')
    outcome=run_exp1.record_outcome(tmp_path,0,{})
    assert not outcome['completed'] and outcome['invalid_environment']


def test_entire_paired_block_moves_outside_official_analysis_tree(tmp_path, monkeypatch):
    monkeypatch.setattr(study,'ROOT',tmp_path)
    root=tmp_path/'results/official/exp1/new'
    plan=[(1,('baseline','one','sat',False)),(1,('baseline_control','one','sat',False)),(2,('baseline','one','sat',False))]
    for rep,task in plan:
        path=study.run_folder(root,task,rep); path.mkdir(parents=True)
        (path/'meta.json').write_text('{}')
    destination=study.exclude_block(root,plan,1,1,{'reason':'temperature_limit'})
    assert not study.run_folder(root,plan[0][1],1).exists()
    assert not study.run_folder(root,plan[1][1],1).exists()
    assert study.run_folder(root,plan[2][1],2).exists()
    assert len(list(root.rglob('meta.json')))==1
    assert len(list(destination.rglob('meta.json')))==2
    assert not json.loads((destination/'exclusion.json').read_text())['included_in_official_N']
