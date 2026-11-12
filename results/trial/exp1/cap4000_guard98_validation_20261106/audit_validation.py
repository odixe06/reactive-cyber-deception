"""Audit actual fourteen-run cohort; preserve baseline method defects as outcomes."""
import csv
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
sys.path.insert(0,str(ROOT))
from experiments.exp1.run import run_folder
from rcd.netexp.analyze_exp1_integrity import audit_run,run_metrics


def rows(path):
    with path.open() as fh:
        return list(csv.DictReader(fh))


def main():
    manifest=json.loads((OUT/'manifest.json').read_text())
    receipt=json.loads((OUT/'workflow_receipt.json').read_text())
    assert receipt['planned']==receipt['complete_metadata']==14
    assert not receipt['controlled_pause'] and receipt['excluded_blocks']==0
    assert not list((ROOT/'results/trial/exp1/runtime_exclusions'/OUT.name).glob('block*'))
    for name,digest in manifest['source_hashes'].items():
        assert hashlib.sha256((OUT/'source'/name).read_bytes()).hexdigest()==digest
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest
    assert len(manifest['plan'])==14
    policy=manifest['host_policy']
    assert json.loads((OUT/'host_policy_campaign_start.json').read_text())==policy
    expected={'/rcd-controller':('2',2*2**30),'/rcd-lab':('4-7',6*2**30),'/rcd-ids':('4-7',2**30)}
    metrics,ops=[],[]
    for task in manifest['plan']:
        arm,case,env,probe=task['arm'],task['case'],task['env'],task['echo_probe']
        run=run_folder(OUT,(arm,case,env,probe),task['rep'])
        assert not (run/'environment_invalid.json').exists()
        outcome=json.loads((run/'outcome.json').read_text())
        assert outcome['completed'] and not outcome['timed_out'] and outcome['returncode']==0
        before=json.loads((run/'allocation_before_workload.json').read_text())
        after=json.loads((run/'allocation.json').read_text());assert before==after
        for name,(cpu,ram) in expected.items():
            assert (after[name]['cpuset'],after[name]['memory'],after[name]['image'])==(cpu,ram,manifest['images'][name])
        assert (run/'cpu_lock_before_workload.json').read_bytes()==(run/'cpu_lock.json').read_bytes()
        assert json.loads((run/'host_policy_before_workload.json').read_text())==policy
        assert json.loads((run/'host_policy_after_workload.json').read_text())==policy
        startup=json.loads((run/'startup.json').read_text());assert all(s['running'] for s in startup.values())
        assert startup['/rcd-controller']['command']==['ryu-manager','--default-log-level','30','--ofp-tcp-listen-port','6653','rcd_controller.author_baseline']
        flows=audit_run(run)
        assert flows==json.loads((run/'integrity_run.json').read_text())
        metric=run_metrics(run,OUT,flows)
        assert metric['capture_missing_ids']==metric['ids_missing_sent_ids']==metric['daq_dropped']==0
        assert metric['daq_counters_known']
        if env=='sat':
            assert metric['generator_reports']==30 and .9<=metric['generator_rate_fraction']<=1.1
        else:
            assert metric['generator_reports']==0
        metrics.append(metric)
        sent=[r for p in run.glob('rtt_*.csv') for r in rows(p) if int(r['i'])>0]
        assert len(sent)==(500 if case=='two' else 250)
        lo=min(float(r['t_send']) for r in sent)
        hi=max(float(r['t_send'])+(float(r['rtt_ms'])/1000 if r['rtt_ms'] else 10) for r in sent)
        all_host=rows(run/'host_samples.csv')
        assert max(float(s['cpu_package_temp_millideg'])/1000 for s in all_host)<=98
        host=[s for s in all_host if lo<=float(s['t'])<=hi]
        span=float(host[-1]['monotonic_s'])-float(host[0]['monotonic_s'])
        thermal=(int(host[-1]['core_throttle_total_time_ms'])-int(host[0]['core_throttle_total_time_ms']))/1000
        ops.append({'run':str(run.relative_to(OUT)),'arm':arm,'case':case,'env':env,'probe':probe,
                    'active_window_s':hi-lo,'sampled_span_s':span,'sampled_span_coverage':span/(hi-lo),
                    'completed_reply_rows_per_s':sum(bool(r['rtt_ms']) for r in sent)/(hi-lo),
                    'core_thermal_status_s':thermal,'core_thermal_status_fraction':thermal/span,
                    'cpu2_freq_median_ghz':float(np.median([float(s['cpu2_freq_khz'])/1e6 for s in host])),
                    'cpu2_freq_p05_ghz':float(np.quantile([float(s['cpu2_freq_khz'])/1e6 for s in host],.05)),
                    'active_temp_max_c':max(float(s['cpu_package_temp_millideg'])/1000 for s in host),
                    'whole_monitor_temp_max_c':max(float(s['cpu_package_temp_millideg'])/1000 for s in all_host),
                    'outside_cpu_p95':float(np.quantile([float(s['housekeeping_cpu_pct']) for s in host],.95)),
                    'available_ram_min_mb':min(float(s['host_mem_available_mb']) for s in host),
                    'swapout_delta_bytes':int(host[-1]['swap_out_bytes'])-int(host[0]['swap_out_bytes'])})
    pd.DataFrame(metrics).to_csv(OUT/'audited_run_metrics.csv',index=False)
    pd.DataFrame(ops).to_csv(OUT/'operational_by_run.csv',index=False)
    preserved=[{key:m[key] for key in ('run','reply_coverage_min','reply_id_mismatches','backend_missing_total','rtt_p99_worst_client')}
               for m in metrics if m['reply_coverage_min']<1 or m['backend_missing_total']>0 or (m['reply_id_mismatches'] or 0)>0]
    result={'audit':'pass','candidate_runtime_validated':True,'complete_runs':14,'operational_exclusions':0,
            'source_sha_count':len(manifest['source_hashes']),'allocation_policy_startup_lock_verified':True,
            'capture_missing_ids':0,'ids_missing_sent_ids':0,'daq_dropped':0,
            'all_alert_schedules_correct':all(m['alert_schedule_success_all'] for m in metrics),
            'all_routes_correct':all(m['handover_route_success_all'] for m in metrics),
            'preserved_method_outcomes':preserved,'clock_step_abs_max_ms':max(m['clock_step_abs_max_ms'] for m in metrics),
            'active_core_thermal_status_total_s':sum(o['core_thermal_status_s'] for o in ops),
            'outside_cpu_p95_max':max(o['outside_cpu_p95'] for o in ops),
            'official_imported_samples':0,
            'limits':'N1 per scenario validates measurement runtime, not method success or universal immunity to host interference. Thermal-state time is not lost performance; no comparison establishes causal heat-only latency penalty.'}
    (OUT/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result),flush=True)


if __name__=='__main__':
    main()
