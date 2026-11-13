"""Calibrate one predeclared lab ceiling against bounded external CPU/RAM load."""
import argparse
import copy
import csv
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import signal
import subprocess
import sys
import time

import psutil
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from experiments.exp1.host_policy import capture_policy,load_policy
from experiments.exp1.resources import verify_allocation,verify_startup
from experiments.cpu_lock import verify_cpu_lock
from experiments.exp1.study import environment
from experiments.exp1.report_runtime_robustness import continuation_inputs
from rcd.netexp.run_exp1 import run_one,cpu_package_temperature_sensor
from rcd.netexp.measurement_guard import wait_until_cool
from rcd.netexp.analyze_exp1_integrity import audit_run,run_metrics


def write(path,value):
    path.write_text(json.dumps(value,indent=2)+'\n')


def interrupted(sig,_frame):
    raise SystemExit(128+sig)


def capture_lab_memory():
    base=Path('/sys/fs/cgroup/rcd.slice')
    return {'current_bytes':int((base/'memory.current').read_text()),
            'peak_bytes':int((base/'memory.peak').read_text()),
            'swap_bytes':int((base/'memory.swap.current').read_text()),
            'events':{k:int(v) for k,v in (line.split() for line in (base/'memory.events').read_text().splitlines())},
            'pressure':(base/'memory.pressure').read_text()}


def lab_memory_checks(before,after):
    return {'lab_no_swap':before['swap_bytes']==after['swap_bytes']==0,
            'lab_no_oom':all(after['events'].get(k,0)==before['events'].get(k,0)
                             for k in ('oom','oom_kill','oom_group_kill'))}


def verify_partition_budget():
    from scripts.exp1_scheduler_partition import capture
    from scripts.exp1_kaggle_budget import CGROUP,SLICE,discover,verify_budget
    partition=capture()
    assert partition['cpuset.cpus.partition']=='root' and partition['cpuset.cpus.exclusive']==partition['cpuset.cpus.exclusive.effective']=='2-7','Exclusive scheduler partition not active'
    verify_budget()
    uncovered=[p['pid'] for p in discover(os.getuid()) if not p['cgroup'].startswith('/'+SLICE+'/')]
    assert not uncovered,f'Local Kaggle launchers outside declared budget: {uncovered}'
    return {'partition':partition,'kaggle_cpu_max':(CGROUP/'cpu.max').read_text().strip(),
            'kaggle_cpus':(CGROUP/'cpuset.cpus.effective').read_text().strip(),
            'kaggle_io_max':(CGROUP/'io.max').read_text().strip(),'uncovered_kaggle_pids':uncovered}


def operational_checks(run,metric,protocol):
    sent=[r for p in run.glob('rtt_*.csv') for r in csv.DictReader(p.open()) if int(r['i'])>0]
    lo=min(float(r['t_send']) for r in sent)
    hi=max(float(r['t_send'])+(float(r['rtt_ms'])/1000 if r['rtt_ms'] else 10) for r in sent)
    with (run/'host_samples.csv').open() as fh:
        host=[r for r in csv.DictReader(fh) if lo<=float(r['t'])<=hi]
    span=float(host[-1]['monotonic_s'])-float(host[0]['monotonic_s'])
    fraction=(int(host[-1]['core_throttle_total_time_ms'])-int(host[0]['core_throttle_total_time_ms']))/1000/span
    outside=float(np.quantile([float(r['housekeeping_cpu_pct']) for r in host],.95))
    checks={'replies':metric['reply_coverage_min']==1,'control_route':metric['handover_route_success_all'],
            'alerts':metric['alert_schedule_success_all'],'capture':metric['capture_missing_ids']==metric['ids_missing_sent_ids']==0,
            'daq':metric['daq_counters_known'] and metric['daq_dropped']==0,
            'load':metric['generator_reports']==30 and .9<=metric['generator_rate_fraction']<=1.1,
            'thermal_bound':fraction<=protocol['maximum_core_thermal_active_fraction_per_run'],
            'outside_scope':outside<=protocol['maximum_housekeeping_cpu_p95_pct'],
            'ram_headroom':min(float(r['host_mem_available_mb']) for r in host)*2**20>=protocol['minimum_available_ram_bytes'],
            'no_swapout':int(host[-1]['swap_out_bytes'])==int(host[0]['swap_out_bytes'])}
    ops={'active_window_s':hi-lo,'thermal_active_fraction':fraction,'outside_cpu_p95':outside,
         'completed_requests_per_s':sum(bool(r['rtt_ms']) for r in sent)/(hi-lo)}
    return checks,ops


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--ceiling-mhz',type=int,choices=(4000,3900,3800,3600,3400),required=True)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--timing-diagnostic',action='store_true')
    ap.add_argument('--confirmation',action='store_true')
    ap.add_argument('--isolation-pilot',action='store_true')
    ap.add_argument('--partition-pilot',action='store_true')
    ap.add_argument('--continue-from',type=Path)
    args=ap.parse_args();os.chdir(ROOT)
    out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    assert not (out/'protocol.json').exists(),'Fresh root required; preserve attempted data'
    assert not args.confirmation or (args.timing_diagnostic and not args.continue_from),'Confirmation requires fresh diagnostic with no parent'
    assert not args.isolation_pilot or (args.timing_diagnostic and not args.confirmation and not args.continue_from),'Isolation pilot requires fresh diagnostic with no parent'
    assert not args.partition_pilot or args.isolation_pilot,'Partition pilot requires isolation pilot guards'
    protocol_name=('runtime_partition_pilot_protocol.json' if args.partition_pilot else
                   'runtime_isolation_pilot_protocol.json' if args.isolation_pilot else
                   'runtime_timing_confirmation_protocol.json' if args.confirmation else
                   'runtime_timing_diagnostic_protocol.json' if args.timing_diagnostic else 'runtime_robustness_protocol.json')
    protocol_path=ROOT/'experiments/exp1'/protocol_name
    protocol=json.loads(protocol_path.read_text())
    assert args.ceiling_mhz in protocol['ceiling_mhz_candidates'],'Requested ceiling not authorized by selected protocol'
    expected=copy.deepcopy(load_policy())
    for n in range(2,8):expected['policies'][str(n)]['scaling_max_freq']=str(args.ceiling_mhz*1000)
    assert capture_policy()==expected,'Apply requested lab-only cap before launching'
    images=json.loads((ROOT/'experiments/exp1/image_manifest.json').read_text())['images']
    command=['ryu-manager','--default-log-level','30','--ofp-tcp-listen-port','6653','rcd_controller.author_baseline']
    reference=json.loads((ROOT/'results/trial/exp1/cap4000_guard98_validation_20261106/manifest.json').read_text())
    paths=[ROOT/name for name in reference['source_hashes']]
    paths.extend([Path(__file__),protocol_path,ROOT/'experiments/exp1/background_challenge.py',
                  ROOT/'experiments/exp1/report_runtime_robustness.py'])
    if args.partition_pilot:
        paths.extend([ROOT/'scripts/exp1_scheduler_partition.py',ROOT/'scripts/exp1_kaggle_budget.py'])
    hashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    rng=random.Random(protocol['seed']);queue=[]
    for rep in range(1,protocol['repetitions_per_case_condition']+1):
        cases=list(protocol['cases']);rng.shuffle(cases)
        for case in cases:
            conditions=list(protocol['conditions']);rng.shuffle(conditions)
            queue.extend({'case':case,'rep':rep,'condition':c} for c in conditions)
    manifest={'design':protocol,'ceiling_mhz':args.ceiling_mhz,'expected_policy':expected,
              'images':images,'queue':queue,'source_hashes':hashes,'official_imported_samples':0,
              'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip()}
    if args.continue_from:
        assert args.timing_diagnostic,'Continuation authorized for timing diagnostic only'
        parent=args.continue_from.resolve()
        pause=json.loads((parent/'pause_audit.json').read_text())
        assert pause['status']=='paused_by_owner_for_shutdown'
        old,retained,pairs=continuation_inputs(parent)
        assert old['design']==protocol and old['expected_policy']==expected and old['images']==images
        assert old['queue']==queue,'Parent schedule differs'
        allowed={'experiments/exp1/runtime_robustness.py','experiments/exp1/report_runtime_robustness.py'}
        assert all(name in allowed or hashes.get(name)==digest for name,digest in old['source_hashes'].items()),'Measurement source changed'
        manifest['queue']=[task for task in queue if (task['case'],task['rep']) not in pairs]
        assert manifest['queue'],'No incomplete pairs remain'
        manifest['continuation']={'parent_root':str(parent),'parent_boot_id':pause['boot_id'],
            'parent_file_hashes':{name:hashlib.sha256((parent/name).read_bytes()).hexdigest()
                                  for name in ('protocol.json','readiness.json','pause_audit.json')},
            'retained_pairs':sorted([list(key) for key in pairs]),'retained_observations':len(retained),
            'rule':'Re-run both conditions of any incomplete parent pair in the new boot; preserve singleton raw.'}
        queue=manifest['queue']
    write(out/'protocol.json',manifest)
    for name in hashes:
        dest=out/'source'/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,dest)
    report={'status':'running','planned':len(queue),'attempts':[],'official_imported_samples':0}
    challenge=None

    def verify_policy():
        assert capture_policy()==expected,'Configured host policy changed'
        assert all(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==v for name,v in hashes.items()),'Frozen source changed'
        if args.partition_pilot:verify_partition_budget()

    def stop_challenge():
        nonlocal challenge
        if challenge is not None:
            if challenge.poll() is None:challenge.terminate()
            challenge.wait(timeout=10)
            challenge=None

    signal.signal(signal.SIGTERM,interrupted);signal.signal(signal.SIGINT,interrupted)
    try:
        for index,task in enumerate(queue,1):
            print(f'ROBUSTNESS_ATTEMPT {index}/{len(queue)} {task}',flush=True)
            verify_policy()
            entry={**task,'index':index,'completed':False};report['attempts'].append(entry)
            ready=out/f'challenge_{index:02d}.json'
            if task['condition']=='challenge':
                log=(out/f'challenge_{index:02d}.log').open('w')
                try:
                    challenge=subprocess.Popen(['taskset','-c','0-1,8-15',sys.executable,'-B','-u',
                        str(ROOT/'experiments/exp1/background_challenge.py'),'--ready',str(ready)],stdout=log,stderr=subprocess.STDOUT)
                finally:log.close()
                deadline=time.monotonic()+30
                while not ready.exists() and challenge.poll() is None and time.monotonic()<deadline:time.sleep(.1)
                assert ready.exists() and challenge.poll() is None,'Challenge failed readiness'
                state=json.loads(ready.read_text());assert state['resident_bytes_actual']>=protocol['challenge_resident_bytes']
                time.sleep(protocol['challenge_warmup_s'])
                assert all(set(psutil.Process(pid).cpu_affinity())=={cpu} for cpu,pid in zip(protocol['challenge_cpu_ids'],state['worker_pids']))
            limits={'resume_cpu_package_c':protocol['resume_c'],'cool_stable_seconds':protocol['cool_stable_s'],
                    'cool_timeout_seconds':protocol['admission_timeout_s']}
            if not wait_until_cool(cpu_package_temperature_sensor(),limits,out/f'admission_{index:02d}.json'):
                entry['status']='admission_unavailable';report['status']='candidate_failed_admission';break
            if psutil.virtual_memory().available<protocol['minimum_available_ram_bytes']:
                entry['status']='insufficient_ram';report['status']='candidate_failed_ram';break

            def preflight(run):
                verify_policy();verify_startup(run,images,command);verify_cpu_lock(run)
                shutil.copyfile(run/'cpu_lock.json',run/'cpu_lock_before_workload.json')
                write(run/'trial_host_policy_before.json',capture_policy())
                if args.partition_pilot:
                    write(run/'trial_infrastructure_before.json',verify_partition_budget())
                if args.isolation_pilot:
                    entry['lab_memory_before']=capture_lab_memory()
                    write(run/'lab_memory_before.json',entry['lab_memory_before'])
                if challenge is not None:
                    assert challenge.poll() is None,'Challenge exited before traffic'
                    entry['challenge_start_cpu_s']=sum(sum(psutil.Process(pid).cpu_times()[:2]) for pid in state['worker_pids'])
                    entry['challenge_start_monotonic']=time.monotonic()

            run=run_one(task['case'],'sat',task['rep'],250,30,.015,
                        out/task['condition']/'controls/baseline',extra_env=environment('baseline_control',task['case']),
                        sat_mode='paced',sat_payload=56,capture_drain_s=2,capture_snaplen=0,
                        preflight=preflight,temperature_limit_c=protocol['guard_c'])
            entry['run']=str(run.relative_to(out));verify_policy();verify_allocation(run,images);verify_cpu_lock(run)
            write(run/'trial_host_policy_after.json',capture_policy())
            if args.partition_pilot:
                write(run/'trial_infrastructure_after.json',verify_partition_budget())
            if args.isolation_pilot:
                entry['lab_memory_after']=capture_lab_memory()
                write(run/'lab_memory_after.json',entry['lab_memory_after'])
            if challenge is not None:
                assert challenge.poll() is None,'Challenge exited during traffic'
                seconds=sum(sum(psutil.Process(pid).cpu_times()[:2]) for pid in state['worker_pids'])-entry['challenge_start_cpu_s']
                entry['challenge_cpu_cores_mean']=seconds/(time.monotonic()-entry['challenge_start_monotonic'])
            for service in ('controller','ids'):
                (run/f'{service}_stdout.txt').write_text(subprocess.check_output(['docker','logs',f'rcd-{service}'],stderr=subprocess.STDOUT,text=True))
            outcome=json.loads((run/'outcome.json').read_text());entry['outcome']=outcome
            if (run/'environment_invalid.json').exists():
                entry['status']='guard_rejected';report['status']='candidate_failed_guard'
            elif not outcome['completed']:
                entry['status']='workload_failure';report['status']='candidate_failed_workload'
            else:
                write(run/'study.json',{'arm':'baseline_control',**task})
                flows=audit_run(run);write(run/'integrity_run.json',flows);metric=run_metrics(run,out,flows)
                checks,ops=operational_checks(run,metric,protocol)
                if args.isolation_pilot:
                    checks.update(lab_memory_checks(entry['lab_memory_before'],entry['lab_memory_after']))
                if challenge is not None:
                    target=len(protocol['challenge_cpu_ids'])*protocol['challenge_cpu_duty_fraction_per_logical_cpu']
                    checks['challenge_cpu_delivered']=.8*target<=entry['challenge_cpu_cores_mean']<=1.2*target
                entry.update(completed=True,metrics=metric,checks=checks,operational=ops,status='complete')
                record_only=protocol.get('record_only_checks',['thermal_bound'] if protocol.get('thermal_state_record_only') else [])
                blocking={k:v for k,v in checks.items() if k not in record_only}
                if not all(blocking.values()):report['status']='candidate_failed_operational_checks'
            stop_challenge()
            subprocess.run(['docker','stop','rcd-controller','rcd-ids','rcd-lab'],capture_output=True,check=True)
            write(out/'readiness.json',report)
            if report['status']!='running':break
        else:report['status']='all_planned_attempts_recorded'
    except Exception as error:
        report.update(status='failed',error=f'{type(error).__name__}: {error}');raise
    finally:
        stop_challenge()
        subprocess.run(['docker','stop','rcd-controller','rcd-ids','rcd-lab'],capture_output=True,check=False)
        write(out/'readiness.json',report)
    print(json.dumps({'status':report['status'],'attempts':len(report['attempts']),'planned':len(queue)}),flush=True)
    print('RUNTIME_ROBUSTNESS_PHASE_COMPLETE',flush=True)


if __name__=='__main__':
    main()
