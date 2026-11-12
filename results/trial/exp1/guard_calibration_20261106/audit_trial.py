"""Recompute raw integrity and operational active-window summaries."""
import csv
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
sys.path.insert(0, str(ROOT))
from rcd.netexp.analyze_exp1_integrity import audit_run, run_metrics


def rows(path):
    with path.open() as fh:
        return list(csv.DictReader(fh))


def dump_csv(path, values):
    if values:
        with path.open('w') as fh:
            writer = csv.DictWriter(fh, fieldnames=list(values[0]))
            writer.writeheader()
            writer.writerows(values)


def main():
    protocol = json.loads((OUT / 'protocol.json').read_text())
    report = json.loads((OUT / 'readiness.json').read_text())
    assert report['status'] == 'all_planned_attempts_recorded'
    assert len(report['attempts']) == len(protocol['queue']) == 12
    assert report['profile_after'] == protocol['profile']
    assert report['canonical_guard_unchanged']
    assert hashlib.sha256((OUT / 'run_trial.py').read_bytes()).hexdigest() == protocol['runner_sha256']
    assert all(hashlib.sha256((OUT / 'source' / name).read_bytes()).hexdigest() == value
               for name, value in protocol['source_hashes'].items())
    metrics_rows, operational, windows, attempts = [], [], [], []
    for index, (entry, planned) in enumerate(zip(report['attempts'], protocol['queue']), 1):
        assert all(entry[k] == v for k, v in planned.items())
        run = OUT / entry['run']
        before = json.loads((run / 'allocation_before_workload.json').read_text())
        after = json.loads((run / 'allocation.json').read_text())
        assert before == after
        expected = {'/rcd-controller': ('2', 2 * 2**30), '/rcd-lab': ('4-7', 6 * 2**30),
                    '/rcd-ids': ('4-7', 2**30)}
        for name, (cpus, memory) in expected.items():
            assert (after[name]['cpuset'], after[name]['memory']) == (cpus, memory)
            assert after[name]['image'] == protocol['images'][name]
        assert (run / 'cpu_lock.json').read_bytes() == (run / 'cpu_lock_before_workload.json').read_bytes()
        startup = json.loads((run / 'startup.json').read_text())
        assert all(s['running'] for s in startup.values())
        assert startup['/rcd-controller']['command'] == ['ryu-manager', '--default-log-level', '30',
                                                       '--ofp-tcp-listen-port', '6653', 'rcd_controller.author_baseline']
        outcome = json.loads((run / 'outcome.json').read_text())
        assert outcome == entry['outcome']
        inv = json.loads((run / 'invocation.json').read_text())
        assert (inv['count'], inv['saturators'], inv['sat_interval'], inv['sat_payload']) == (250, 30, .015, 56)
        admission = json.loads((OUT / f'admission_{index:02d}.json').read_text())
        assert admission['status'] == 'ready' and admission['stable_s'] >= 10 and admission['measured_c'] <= 80
        samples = rows(run / 'host_samples.csv')
        sent = [r for p in run.glob('rtt_*.csv') for r in rows(p) if int(r['i']) > 0]
        temp = [float(s['cpu_package_temp_millideg']) / 1000 for s in samples]
        attempts.append({'index': index, **planned, 'status': entry['status'],
                         'sample_count': len(samples), 'max_sampled_c': max(temp), 'request_rows': len(sent)})
        if entry['status'] == 'guard_rejected':
            guard = json.loads((run / 'environment_invalid.json').read_text())
            assert guard == entry['guard'] and guard['measured_c'] > planned['guard_c']
            assert not outcome['completed'] and outcome['invalid_environment']
            continue
        assert outcome['completed'] and not (run / 'environment_invalid.json').exists()
        assert len(sent) == (500 if planned['case'] == 'two' else 250)
        assert max(temp) <= planned['guard_c']
        flows = audit_run(run)
        metric = run_metrics(run, OUT, flows)
        assert metric == entry['metrics'], str(run)
        metrics_rows.append(metric)
        lo = min(float(r['t_send']) for r in sent)
        hi = max(float(r['t_send']) + float(r['rtt_ms']) / 1000 for r in sent)
        host = [s for s in samples if lo <= float(s['t']) <= hi]
        span = float(host[-1]['monotonic_s']) - float(host[0]['monotonic_s'])
        thermal_s = (int(host[-1]['core_throttle_total_time_ms']) - int(host[0]['core_throttle_total_time_ms'])) / 1000
        ops = {'guard_c': planned['guard_c'], 'case': planned['case'], 'rep': planned['rep'],
               'run': entry['run'], 'active_window_s': hi-lo,
               'completed_requests_per_s': len(sent)/(hi-lo), 'sampled_span_s': span,
               'sampled_span_coverage': span/(hi-lo), 'core_thermal_status_s': thermal_s,
               'core_thermal_status_fraction': thermal_s/span,
               'active_temp_max_c': max(float(s['cpu_package_temp_millideg'])/1000 for s in host),
               'cpu2_freq_median_ghz': float(np.median([float(s['cpu2_freq_khz'])/1e6 for s in host])),
               'cpu2_freq_p05_ghz': float(np.quantile([float(s['cpu2_freq_khz'])/1e6 for s in host], .05)),
               'outside_cpu_p95': float(np.quantile([float(s['housekeeping_cpu_pct']) for s in host], .95)),
               'available_ram_min_mb': min(float(s['host_mem_available_mb']) for s in host),
               'swapout_delta_bytes': int(host[-1]['swap_out_bytes']) - int(host[0]['swap_out_bytes'])}
        operational.append(ops)
        # Observational windows: no inference that thermal-state time equals lost performance.
        for offset in np.arange(0, hi-lo, 2):
            lower, upper = lo+offset, min(lo+offset+2, hi)
            hs = [s for s in host if lower <= float(s['t']) < upper]
            rs = [float(r['rtt_ms']) for r in sent if lower <= float(r['t_send']) < upper]
            if len(hs) < 2 or not rs:
                continue
            windows.append({'run': entry['run'], 'offset_s': float(offset),
                            'request_count': len(rs), 'rtt_p99_ms': float(np.quantile(rs,.99)),
                            'thermal_counter_delta_ms': int(hs[-1]['core_throttle_total_time_ms'])-int(hs[0]['core_throttle_total_time_ms'])})
    dump_csv(OUT / 'audited_run_metrics.csv', metrics_rows)
    dump_csv(OUT / 'operational_by_run.csv', operational)
    dump_csv(OUT / 'operational_windows_2s.csv', windows)
    dump_csv(OUT / 'attempts.csv', attempts)
    result = {'audit': 'pass', 'attempts': len(attempts), 'completed': len(metrics_rows),
              'guard_rejected': sum(a['status'] == 'guard_rejected' for a in attempts),
              'source_sha_count': len(protocol['source_hashes']), 'profile_unchanged': True,
              'official_imported_samples': 0, 'candidates': report['candidates'],
              'limits': 'Active counter span sampled at 200ms; thermal-state duration is not lost performance. No matched cool control establishes causal heat-only latency penalty.'}
    (OUT / 'audit.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
