"""A host policy mismatch must block traffic and remain visible in artifacts."""
import copy
import json

import pytest

from experiments.exp1 import host_policy
from experiments.exp1 import run as study
from rcd.netexp import run_exp1


@pytest.fixture
def expected(monkeypatch):
    policy = {'profile':'performance','no_turbo':'0','ac_online':'1',
              'policies':{str(n):{'scaling_max_freq':'4000000' if 2 <= n < 8 else '4500000',
                                 'scaling_min_freq':'400000','scaling_governor':'powersave',
                                 'energy_performance_preference':'balance_performance'} for n in range(16)}}
    monkeypatch.setattr(host_policy,'load_policy',lambda:copy.deepcopy(policy))
    return policy


def test_matching_policy_is_saved_without_host_mutation(tmp_path, monkeypatch, expected):
    monkeypatch.setattr(host_policy,'capture_policy',lambda:copy.deepcopy(expected))
    assert host_policy.verify_host_policy(tmp_path,'before_workload') == expected
    assert json.loads((tmp_path/'host_policy_before_workload.json').read_text()) == expected


@pytest.mark.parametrize('path,value',[
    (('profile',),'balanced'),(('no_turbo',),'1'),(('ac_online',),'0'),
    (('policies','2','scaling_max_freq'),'4500000'),
    (('policies','0','scaling_max_freq'),'4200000'),
    (('policies','4','scaling_min_freq'),'1000000'),
    (('policies','2','scaling_governor'),'performance'),
    (('policies','7','energy_performance_preference'),'power'),
])
def test_policy_drift_rejected_and_actual_readback_preserved(tmp_path,monkeypatch,expected,path,value):
    changed=copy.deepcopy(expected)
    parent=changed
    for key in path[:-1]:
        parent=parent[key]
    parent[path[-1]]=value
    monkeypatch.setattr(host_policy,'capture_policy',lambda:changed)
    with pytest.raises(RuntimeError,match='policy differs'):
        host_policy.verify_host_policy(tmp_path,'after_workload')
    assert json.loads((tmp_path/'host_policy_after_workload.json').read_text()) == changed


def test_wrong_host_policy_prevents_measured_workload(tmp_path,monkeypatch,expected):
    changed=copy.deepcopy(expected)
    changed['profile']='balanced'
    monkeypatch.setattr(host_policy,'capture_policy',lambda:changed)
    monkeypatch.setattr(run_exp1,'ROOT',tmp_path)
    monkeypatch.setattr(run_exp1,'start_stack',lambda *_:True)
    monkeypatch.setattr(study,'verify_startup',lambda *_:None)
    monkeypatch.setattr(study,'verify_cpu_lock',lambda *_:None)
    calls=[]
    monkeypatch.setattr(run_exp1,'sh',lambda cmd,*a,**kw:calls.append(cmd))
    run=run_exp1.run_one('one','nosat',1,250,30,.015,tmp_path/'baseline',
                         preflight=lambda p:study.locked_startup(p,{},[]))
    assert not any('/work/lab/exp1.py' in call for call in calls)
    assert 'policy differs' in (run/'startup_error.txt').read_text()
    assert not (run/'meta.json').exists()
