import csv
import json
from pathlib import Path
import sys

import pytest

from experiments.exp1.runtime_robustness import operational_checks,lab_memory_checks
from experiments.exp1.report_runtime_robustness import paired_interval
from experiments.exp1.report_runtime_robustness import main as report_main
from experiments.exp1.report_runtime_robustness import continuation_inputs
import hashlib


def test_protocol_keeps_challenge_off_lab_and_guard_bounded():
    p=json.loads(Path('experiments/exp1/runtime_robustness_protocol.json').read_text())
    assert not set(p['challenge_cpu_ids'])&set(range(2,8))
    assert p['guard_c']<=98 and p['challenge_cpu_duty_fraction_per_logical_cpu']<=.25
    assert p['challenge_resident_bytes']==2*2**30


def test_confirmation_locks_N8_and_preserves_measurement_settings():
    old=json.loads(Path('experiments/exp1/runtime_timing_diagnostic_protocol.json').read_text())
    new=json.loads(Path('experiments/exp1/runtime_timing_confirmation_protocol.json').read_text())
    assert new['repetitions_per_case_condition']==8 and new['thermal_state_record_only']
    assert {k for k in old if old[k]!=new[k]}=={
        'status','repetitions_per_case_condition','required_checks','timing_analysis','selection'}


@pytest.mark.parametrize('swap,oom,accepted',[(0,0,True),(4096,0,False),(0,1,False)])
def test_isolation_lab_checks_reject_swap_or_oom(swap,oom,accepted):
    before={'swap_bytes':0,'events':{'oom':2,'oom_kill':0}}
    after={'swap_bytes':swap,'events':{'oom':2+oom,'oom_kill':0}}
    assert all(lab_memory_checks(before,after).values())==accepted


def test_isolation_protocol_records_external_load_and_keeps_lab_guards():
    p=json.loads(Path('experiments/exp1/runtime_isolation_pilot_protocol.json').read_text())
    assert p['record_only_checks']==['thermal_bound','outside_scope','no_swapout']
    assert set(p['required_runtime_checks'])=={'lab_no_swap','lab_no_oom'}
    assert p['guard_c']==98 and p['maximum_paired_timing_change_fraction']==.01
    assert p['ceiling_mhz_candidates']==[3800,3600]


@pytest.mark.parametrize('ceiling',[3400,3600])
def test_extra_caps_not_implicitly_authorized_for_old_timing_protocol(tmp_path,monkeypatch,ceiling):
    from experiments.exp1.runtime_robustness import main
    monkeypatch.setattr(sys,'argv',['runtime','--ceiling-mhz',str(ceiling),'--timing-diagnostic','--out',str(tmp_path/'new')])
    with pytest.raises(AssertionError,match='not authorized by selected protocol'):main()


def test_partition_pilot_preserves_workload_and_timing_criteria():
    old=json.loads(Path('experiments/exp1/runtime_isolation_pilot_protocol.json').read_text())
    new=json.loads(Path('experiments/exp1/runtime_partition_pilot_protocol.json').read_text())
    assert {k for k in old if old[k]!=new[k]}=={
        'status','ceiling_mhz_candidates','selection','scope','required_checks','timing_analysis'}
    assert new['infrastructure']['lab_scheduler_partition']=='root'
    assert new['ceiling_mhz_candidates']==[3600,3400]
    assert new['maximum_paired_timing_change_fraction']==.01
    assert new['maximum_paired_timing_change_fraction_by_metric']=={'rtt_p99_worst_client':.03}


@pytest.mark.parametrize('field,ratio,passed',[
    ('rtt_p99_worst_client',1.02,True),('rtt_p99_worst_client',.98,True),
    ('rtt_p99_worst_client',1.031,False),('rtt_p99_worst_client',.969,False),
    ('rtt_mean_clients',1.02,False),('completed_requests_per_s',1.02,False)])
def test_partition_report_relaxes_only_p99_and_retains_one_percent_reference(
        tmp_path,monkeypatch,field,ratio,passed):
    design=json.loads(Path('experiments/exp1/runtime_partition_pilot_protocol.json').read_text())
    design['cases']=['two'];attempts=[]
    for rep in range(1,7):
        for condition in design['conditions']:
            metrics={'rtt_mean_clients':150.,'rtt_p99_worst_client':155.}
            operational={'completed_requests_per_s':13.}
            if condition=='challenge':
                group=operational if field in operational else metrics
                group[field]*=ratio
            attempts.append({'case':'two','rep':rep,'condition':condition,'completed':True,
                'checks':{'replies':True,'lab_no_swap':True,'lab_no_oom':True},
                'metrics':metrics,'operational':operational})
    (tmp_path/'protocol.json').write_text(json.dumps({'design':design,'ceiling_mhz':3600,'source_hashes':{}}))
    (tmp_path/'readiness.json').write_text(json.dumps({'status':'all_planned_attempts_recorded',
        'planned':12,'attempts':attempts}))
    monkeypatch.setattr(sys,'argv',['report','--root',str(tmp_path)])
    report_main();result=json.loads((tmp_path/'sensitivity.json').read_text())
    assert result['diagnostic_timing_within_tolerance']==passed
    assert not result['qualified']
    row=next(row for row in result['paired'] if row['metric']==field)
    assert row['tolerance_pass']==passed and not row['reference_1pct_pass']
    assert row['tolerance_fraction']==(.03 if field=='rtt_p99_worst_client' else .01)


def test_partition_guard_rejects_unbudgeted_local_launcher(tmp_path,monkeypatch):
    from experiments.exp1.runtime_robustness import verify_partition_budget
    from scripts import exp1_scheduler_partition as partition,exp1_kaggle_budget as budget
    monkeypatch.setattr(partition,'capture',lambda:{'cpuset.cpus.partition':'root',
        'cpuset.cpus.exclusive':'2-7','cpuset.cpus.exclusive.effective':'2-7'})
    monkeypatch.setattr(budget,'verify_budget',lambda:None)
    monkeypatch.setattr(budget,'discover',lambda uid:[{'pid':123,'cgroup':'/user.slice/session.scope'}])
    with pytest.raises(AssertionError,match='outside declared budget'):
        verify_partition_budget()


def test_checks_reject_throttling_and_swap_despite_successful_replies(tmp_path):
    (tmp_path/'rtt_a1.csv').write_text('i,t_send,rtt_ms,reply\n1,100,1000,ok\n2,101,1000,ok\n')
    fields=['t','monotonic_s','core_throttle_total_time_ms','housekeeping_cpu_pct','host_mem_available_mb','swap_out_bytes']
    with (tmp_path/'host_samples.csv').open('w') as fh:
        writer=csv.DictWriter(fh,fieldnames=fields);writer.writeheader()
        writer.writerow(dict(zip(fields,[100,10,0,25,6000,0])))
        writer.writerow(dict(zip(fields,[102,12,10,25,6000,4096])))
    metric={'reply_coverage_min':1,'handover_route_success_all':True,'alert_schedule_success_all':True,
            'capture_missing_ids':0,'ids_missing_sent_ids':0,'daq_counters_known':True,'daq_dropped':0,
            'generator_reports':30,'generator_rate_fraction':1}
    protocol=json.loads(Path('experiments/exp1/runtime_robustness_protocol.json').read_text())
    checks,ops=operational_checks(tmp_path,metric,protocol)
    assert checks['replies'] and not checks['thermal_bound'] and not checks['no_swapout']
    assert ops['thermal_active_fraction']==.005


def test_paired_interval_preserves_known_constant_external_effect():
    baseline=[150,151,152,150,153,151]
    interval=paired_interval([x*1.02 for x in baseline],baseline)
    assert abs(interval['ratio']-1.02)<1e-12
    assert all(abs(x-1.02)<1e-12 for x in interval['ci95'])


def test_pairing_cancels_common_between_block_drift():
    baseline=[100,150,200,300,400,600]
    interval=paired_interval(baseline,baseline)
    assert interval=={'ratio':1.0,'ci95':[1.0,1.0]}


@pytest.mark.parametrize('diagnostic,thermal_ok,swap_ok,expected_pairs',[
    (True,False,True,3),(True,True,True,3),(True,False,False,0),(False,False,True,0)])
@pytest.mark.parametrize('repetitions',[6,8])
def test_diagnostic_reports_timing_without_promoting_or_ignoring_swap(
        tmp_path,monkeypatch,diagnostic,thermal_ok,swap_ok,expected_pairs,repetitions):
    design=json.loads(Path('experiments/exp1/runtime_robustness_protocol.json').read_text())
    design.update(cases=['two'],thermal_state_record_only=diagnostic,repetitions_per_case_condition=repetitions)
    attempts=[]
    for rep in range(1,repetitions+1):
        for condition in design['conditions']:
            ratio=1.02 if condition=='challenge' else 1
            attempts.append({'case':'two','rep':rep,'condition':condition,'completed':True,
                'checks':{'thermal_bound':thermal_ok,'no_swapout':swap_ok},
                'metrics':{'rtt_mean_clients':150*ratio,'rtt_p99_worst_client':155*ratio},
                'operational':{'completed_requests_per_s':13/ratio}})
    (tmp_path/'protocol.json').write_text(json.dumps({'design':design,'ceiling_mhz':3800,'source_hashes':{}}))
    (tmp_path/'readiness.json').write_text(json.dumps({'status':'all_planned_attempts_recorded',
        'planned':2*repetitions,'attempts':attempts}))
    monkeypatch.setattr(sys,'argv',['report','--root',str(tmp_path)])
    report_main()
    result=json.loads((tmp_path/'sensitivity.json').read_text())
    assert not result['qualified'] and len(result['paired'])==expected_pairs
    assert f'N{repetitions} ' in result['limitations']
    if expected_pairs:
        assert not result['diagnostic_timing_within_tolerance']
        assert abs(result['paired'][0]['ratio']-1.02)<1e-12


def make_parent_checkpoint(parent):
    parent.mkdir()
    design=json.loads(Path('experiments/exp1/runtime_timing_diagnostic_protocol.json').read_text())
    design['cases']=['two']
    queue=[{'case':'two','rep':rep,'condition':c} for rep in range(1,7) for c in design['conditions']]
    attempts=[]
    for task in queue[:3]:
        run=f"{task['condition']}/two_r{task['rep']}";path=parent/run;path.mkdir(parents=True)
        (path/'outcome.json').write_text('{"completed":true}')
        (path/'integrity_run.json').write_text('[]')
        ratio=1.02 if task['condition']=='challenge' else 1
        attempts.append({**task,'run':run,'completed':True,'checks':{'thermal_bound':False,'no_swapout':True},
            'metrics':{'rtt_mean_clients':150*ratio,'rtt_p99_worst_client':155*ratio},
            'operational':{'completed_requests_per_s':13/ratio}})
    protocol={'design':design,'ceiling_mhz':3800,'source_hashes':{},'expected_policy':{},'images':{},'queue':queue}
    (parent/'protocol.json').write_text(json.dumps(protocol))
    (parent/'readiness.json').write_text(json.dumps({'status':'running','planned':12,'attempts':attempts}))
    return protocol,attempts


def test_continuation_retains_whole_pairs_and_rejects_parent_quality_failure(tmp_path):
    parent=tmp_path/'parent';protocol,attempts=make_parent_checkpoint(parent)
    _,retained,pairs=continuation_inputs(parent)
    assert pairs=={('two',1)} and len(retained)==2
    assert [a for a in protocol['queue'] if (a['case'],a['rep']) not in pairs][:2]==protocol['queue'][2:4]
    attempts[-1]['checks']['no_swapout']=False
    (parent/'readiness.json').write_text(json.dumps({'attempts':attempts}))
    with pytest.raises(AssertionError,match='Parent quality failure'):continuation_inputs(parent)


def test_continuation_report_uses_fresh_pair_not_old_singleton(tmp_path,monkeypatch):
    parent=tmp_path/'parent';protocol,attempts=make_parent_checkpoint(parent)
    root=tmp_path/'new';root.mkdir()
    # Parent singleton has a deliberately huge value; it must remain raw-only.
    attempts[-1]['metrics']['rtt_mean_clients']=999999
    (parent/'readiness.json').write_text(json.dumps({'status':'running','planned':12,'attempts':attempts}))
    protocol['continuation']={'parent_root':str(parent),'retained_pairs':[['two',1]],
        'parent_file_hashes':{n:hashlib.sha256((parent/n).read_bytes()).hexdigest() for n in ('protocol.json','readiness.json')}}
    fresh=[]
    for task in protocol['queue'][2:]:
        ratio=1.02 if task['condition']=='challenge' else 1
        fresh.append({**task,'completed':True,'checks':{'thermal_bound':False,'no_swapout':True},
            'metrics':{'rtt_mean_clients':150*ratio,'rtt_p99_worst_client':155*ratio},
            'operational':{'completed_requests_per_s':13/ratio}})
    (root/'protocol.json').write_text(json.dumps(protocol))
    (root/'readiness.json').write_text(json.dumps({'status':'all_planned_attempts_recorded','planned':10,'attempts':fresh}))
    monkeypatch.setattr(sys,'argv',['report','--root',str(root)])
    report_main();result=json.loads((root/'sensitivity.json').read_text())
    assert result['complete'] and not result['qualified'] and result['retained_observations']==2
    assert abs(result['paired'][0]['ratio']-1.02)<1e-12
    (parent/'readiness.json').write_text('{}')
    with pytest.raises(AssertionError,match='Parent checkpoint changed'):report_main()


@pytest.mark.parametrize('lab_ok',[True,False,None])
def test_isolation_report_allows_external_exposure_only_with_lab_guards(tmp_path,monkeypatch,lab_ok):
    design=json.loads(Path('experiments/exp1/runtime_isolation_pilot_protocol.json').read_text())
    design['cases']=['two'];attempts=[]
    for rep in range(1,7):
        for condition in design['conditions']:
            checks={'thermal_bound':False,'outside_scope':False,'no_swapout':False,'replies':True}
            if lab_ok is not None:checks.update(lab_no_swap=lab_ok,lab_no_oom=lab_ok)
            attempts.append({'case':'two','rep':rep,'condition':condition,'completed':True,'checks':checks,
                'metrics':{'rtt_mean_clients':150,'rtt_p99_worst_client':155},
                'operational':{'completed_requests_per_s':13}})
    (tmp_path/'protocol.json').write_text(json.dumps({'design':design,'ceiling_mhz':3800,'source_hashes':{}}))
    (tmp_path/'readiness.json').write_text(json.dumps({'status':'all_planned_attempts_recorded','planned':12,'attempts':attempts}))
    monkeypatch.setattr(sys,'argv',['report','--root',str(tmp_path)])
    report_main();result=json.loads((tmp_path/'sensitivity.json').read_text())
    assert not result['qualified'] and not result['operational_pass']
    assert len(result['paired'])==(3 if lab_ok else 0)
    if lab_ok:assert result['diagnostic_timing_within_tolerance']
