"""Raw audit and predeclared comparison, all six attempts retained."""
import csv
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
REF = OUT.parent / 'guard_calibration_20261106'
sys.path.insert(0, str(ROOT))
from rcd.netexp.analyze_exp1_integrity import audit_run, run_metrics


def rows(path):
    with path.open() as fh:
        return list(csv.DictReader(fh))


def main():
    protocol = json.loads((OUT / 'protocol.json').read_text())
    report = json.loads((OUT / 'readiness.json').read_text())
    assert report['status'] == 'all_planned_attempts_recorded'
    assert len(report['attempts']) == len(protocol['queue']) == 6
    assert report['profile_after'] == protocol['profile'] and report['canonical_guard_unchanged']
    assert all(hashlib.sha256((OUT / 'source' / name).read_bytes()).hexdigest() == value
               for name, value in protocol['source_hashes'].items())
    metrics_rows, operational = [], []
    for index, (entry, planned) in enumerate(zip(report['attempts'], protocol['queue']), 1):
        assert all(entry[k] == value for k, value in planned.items())
        run = OUT / entry['run']
        before = json.loads((run / 'allocation_before_workload.json').read_text())
        after = json.loads((run / 'allocation.json').read_text())
        assert before == after
        expected = {'/rcd-controller': ('2', 2*2**30), '/rcd-lab': ('4-7', 6*2**30), '/rcd-ids': ('4-7', 2**30)}
        for name, (cpus, memory) in expected.items():
            assert (after[name]['cpuset'], after[name]['memory']) == (cpus, memory)
            assert after[name]['image'] == protocol['images'][name]
        assert (run / 'cpu_lock.json').read_bytes() == (run / 'cpu_lock_before_workload.json').read_bytes()
        startup = json.loads((run / 'startup.json').read_text())
        assert all(s['running'] for s in startup.values())
        assert startup['/rcd-controller']['command'] == ['ryu-manager', '--default-log-level', '30',
                                                       '--ofp-tcp-listen-port', '6653', 'rcd_controller.author_baseline']
        outcome = json.loads((run / 'outcome.json').read_text())
        assert outcome == entry['outcome'] and outcome['completed']
        assert not (run / 'environment_invalid.json').exists()
        assert entry['status'] == 'valid_completed' and all(entry['checks'].values())
        invocation = json.loads((run / 'invocation.json').read_text())
        assert (invocation['count'], invocation['saturators'], invocation['sat_interval'], invocation['sat_payload']) == (250,30,.015,56)
        admission = json.loads((OUT / f'admission_{index:02d}.json').read_text())
        assert admission['status'] == 'ready' and admission['stable_s'] >= 10 and admission['measured_c'] <= 80
        flows = audit_run(run)
        metric = run_metrics(run, OUT, flows)
        assert metric == entry['metrics']
        metrics_rows.append(metric)
        sent = [r for p in run.glob('rtt_*.csv') for r in rows(p) if int(r['i']) > 0]
        assert len(sent) == (500 if planned['case'] == 'two' else 250)
        lo = min(float(r['t_send']) for r in sent)
        hi = max(float(r['t_send']) + float(r['rtt_ms'])/1000 for r in sent)
        all_host = rows(run / 'host_samples.csv')
        assert max(float(s['cpu_package_temp_millideg'])/1000 for s in all_host) <= 98
        host = [s for s in all_host if lo <= float(s['t']) <= hi]
        span = float(host[-1]['monotonic_s']) - float(host[0]['monotonic_s'])
        thermal = (int(host[-1]['core_throttle_total_time_ms']) - int(host[0]['core_throttle_total_time_ms'])) / 1000
        operational.append({'run':entry['run'],'case':planned['case'],'rep':planned['rep'],
                            'active_window_s':hi-lo,'sampled_span_s':span,'sampled_span_coverage':span/(hi-lo),
                            'completed_requests_per_s':len(sent)/(hi-lo), 'core_thermal_status_s':thermal,
                            'core_thermal_status_fraction':thermal/span,
                            'active_temp_max_c':max(float(s['cpu_package_temp_millideg'])/1000 for s in host),
                            'whole_monitor_temp_max_c':max(float(s['cpu_package_temp_millideg'])/1000 for s in all_host),
                            'cpu2_freq_median_ghz':float(np.median([float(s['cpu2_freq_khz'])/1e6 for s in host])),
                            'outside_cpu_p95':float(np.quantile([float(s['housekeeping_cpu_pct']) for s in host],.95)),
                            'available_ram_min_mb':min(float(s['host_mem_available_mb']) for s in host),
                            'swapout_delta_bytes':int(host[-1]['swap_out_bytes'])-int(host[0]['swap_out_bytes'])})
    metrics = pd.DataFrame(metrics_rows)
    ops = pd.DataFrame(operational)
    metrics.to_csv(OUT / 'audited_run_metrics.csv',index=False)
    ops.to_csv(OUT / 'operational_by_run.csv',index=False)
    reference_metrics = pd.read_csv(REF / 'audited_run_metrics.csv')
    reference_ops = pd.read_csv(REF / 'operational_by_run.csv')
    reference_ops = reference_ops[reference_ops['guard_c'] == 98]
    reference_metrics = reference_metrics[reference_metrics['run'].isin(reference_ops['run'])]
    comparison = []
    for case in ('one','two'):
        m,o = metrics[metrics['case']==case],ops[ops['case']==case]
        rm,ro = reference_metrics[reference_metrics['case']==case],reference_ops[reference_ops['case']==case]
        row = {'case':case,'N_cap':len(m),'N_uncapped':len(rm)}
        for field,group,refgroup in [('rtt_mean_clients',m,rm),('rtt_p99_worst_client',m,rm),
                                   ('completed_requests_per_s',o,ro),('core_thermal_status_s',o,ro),
                                   ('core_thermal_status_fraction',o,ro)]:
            row.update({field+'_cap_mean':float(group[field].mean()),field+'_cap_sd':float(group[field].std()),
                        field+'_uncapped_mean':float(refgroup[field].mean()),field+'_uncapped_sd':float(refgroup[field].std()),
                        field+'_change_pct':float((group[field].mean()/refgroup[field].mean()-1)*100)})
        row['performance_tolerance_pass'] = row['rtt_p99_worst_client_change_pct'] <= 5 and row['completed_requests_per_s_change_pct'] >= -5
        comparison.append(row)
    pd.DataFrame(comparison).to_csv(OUT / 'comparison.csv',index=False)
    result = {'audit':'pass','attempts':6,'completed':6,'guard_rejected':0,'source_sha_count':len(protocol['source_hashes']),
              'profile_unchanged':True,'official_imported_samples':0,'comparison':comparison,
              'limits':'N3/case screening; batch/host confounding, no causal heat-only estimate. Outside CPU p95 36.05% in one capped run retained; no post-hoc exclusion.'}
    (OUT / 'audit.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result),flush=True)


if __name__ == '__main__':
    main()
