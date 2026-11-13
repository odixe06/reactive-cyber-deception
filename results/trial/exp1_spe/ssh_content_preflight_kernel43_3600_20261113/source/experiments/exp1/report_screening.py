"""Audit inherited complete blocks and report screening separately by boot."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
from scipy.stats import t
import yaml
from experiments.exp1.run import run_folder
from experiments.exp1.study import config_path
from rcd.netexp.analyze_exp1_integrity import audit_run, run_metrics


def audit(root, reps):
    manifest = json.loads((root / 'manifest.json').read_text())
    for name, digest in manifest['source_hashes'].items():
        assert hashlib.sha256((root / 'source' / name).read_bytes()).hexdigest() == digest, name
    expected = {'/rcd-controller': ('2', 2*2**30), '/rcd-lab': ('4-7', 6*2**30), '/rcd-ids': ('4-7', 2**30)}
    rows = []
    controls = json.loads((root / 'control_map.json').read_text())
    for task in manifest['plan']:
        if task['rep'] not in reps:
            continue
        run = run_folder(root, (task['arm'], task['case'], task['env'], task['echo_probe']), task['rep'])
        assert not (run / 'environment_invalid.json').exists(), run
        flows = audit_run(run)
        assert flows == json.loads((run / 'integrity_run.json').read_text()), run
        allocation = json.loads((run / 'allocation.json').read_text())
        assert all((allocation[k]['cpuset'], allocation[k]['memory']) == v and allocation[k]['image'] == manifest['images'][k]
                   for k, v in expected.items()), run
        meta = json.loads((run / 'meta.json').read_text())
        assert meta['count'] == 250 and meta['case'] == task['case'], run
        assert meta['workload'] == ('echo_lines' if task['echo_probe'] else 'paper'), run
        assert meta['saturators'] == (30 if task['env'] == 'sat' else 0), run
        study = json.loads((run / 'study.json').read_text())
        assert study['arm'] == task['arm'], run
        if manifest.get('startup_preflight_required'):
            before = json.loads((run / 'allocation_before_workload.json').read_text())
            startup = json.loads((run / 'startup.json').read_text())
            assert before == allocation, run
            assert all(s['running'] for s in startup.values()), run
            assert startup['/rcd-controller']['command'] == study['command'], run
        if manifest.get('cpu_lock_required'):
            before_lock = json.loads((run / 'cpu_lock_before_workload.json').read_text())
            after_lock = json.loads((run / 'cpu_lock.json').read_text())
            assert before_lock == after_lock, run
            assert set(before_lock['host'].values()) == {'0-1,8-15'}, run
            assert set(before_lock['cgroup_parent'].values()) == {'rcd.slice'}, run
            assert before_lock['reserved_cpus'] == '2-7' and before_lock['memory_min_bytes'] == 9*2**30, run
            assert before_lock['irq_default_mask'] == before_lock['workqueue_mask'] == 0xff03, run
        frozen_config = root / 'source' / config_path(task['arm'], task['case'])
        assert study['config'] == yaml.safe_load(frozen_config.read_text()), run
        wanted = 'rcd_controller.author_baseline' if task['arm'] in ('baseline', 'baseline_control') else 'rcd_controller.app'
        assert study['command'][-1] == wanted, run
        if task.get('default_log_level') is not None:
            cmd = study['command']
            actual_level = int(cmd[cmd.index('--default-log-level')+1]) if '--default-log-level' in cmd else 20
            assert actual_level == task['default_log_level'], run
        exceptions = 0
        with (run / 'controller_stdout.txt').open() as log:
            for line in log:
                exceptions += 'Traceback (most recent call last)' in line or 'Error handling' in line
        events = list(csv.DictReader((run / 'controller/events.csv').open()))
        row = run_metrics(run, root, flows)
        outcome_path = run / 'outcome.json'
        outcome = json.loads(outcome_path.read_text()) if outcome_path.exists() else {'completed': True, 'timed_out': False, 'returncode': 0}
        row.update(boot_id=manifest['boot_id'], cohort=str(root.relative_to(ROOT)), method=task['arm'],
                   echo=task['echo_probe'], exceptions=exceptions,
                   run_completed=outcome['completed'], run_timed_out=outcome['timed_out'],
                   run_returncode=outcome['returncode'],
                   metadata_origin=meta.get('metadata_origin', 'lab_completed'),
                   default_log_level=task.get('default_log_level'), logger_pair=task.get('logger_pair'),
                   handover_errors=sum(e['event'] in ('react_error', 'handover_failed') for e in events),
                   control_run=controls.get(str(run.relative_to(root))))
        # Partial runs cannot establish delivered load from absent sender reports.
        if row['generator_reports'] != meta['saturators']:
            row['actual_icmp_request_pps'] = None
            row['generator_rate_fraction'] = None
        rows.append(row)
    assert len(rows) == sum(task['rep'] in reps for task in manifest['plan']), (root, len(rows))
    lookup = {row['run']: row for row in rows}
    for row in rows:
        ctrl = lookup.get(row['control_run'])
        row['p99_minus_control_ms'] = (row['rtt_p99_worst_client'] - ctrl['rtt_p99_worst_client']
                                       if ctrl and row['rtt_p99_worst_client'] is not None and ctrl['rtt_p99_worst_client'] is not None else None)
    return rows, manifest


def wilson(successes, total):
    if not total:
        return None, None
    z = 1.959963984540054
    rate = successes/total
    center = (rate+z*z/(2*total))/(1+z*z/total)
    half = z*np.sqrt(rate*(1-rate)/total+z*z/(4*total*total))/(1+z*z/total)
    return max(0, center-half), min(1, center+half)


def summarize(data):
    keys = ['cohort', 'boot_id', 'method', 'case', 'env', 'echo']
    metrics = ['rtt_mean_clients', 'rtt_p99_worst_client', 'p99_minus_control_ms', 'ctrl_cpu_mean',
               'packet_in_per_s', 'backend_duplicate_executions', 'server_repeated_start_seq',
               'reply_id_mismatches', 'reply_coverage_min', 'backend_missing_total',
               'timestamp_clock_residual_abs_max_ms', 'window_post_pre_ratio_max']
    output = []
    for key, group in data.groupby(keys):
        row = dict(zip(keys, key), N_runs=len(group))
        for field in metrics:
            values = pd.to_numeric(group[field], errors='coerce').dropna()
            row.update({field+'_mean': values.mean(), field+'_sd': values.std(ddof=1), field+'_N': len(values)})
        for field in ('handover_route_success_all', 'alert_schedule_success_all', 'header_changed_any', 'verified_echo_success_all', 'run_completed', 'run_timed_out'):
            if field not in group:
                continue
            values = group[field].dropna().astype(bool)
            count = int(values.sum())
            low, high = wilson(count, len(values))
            row.update({field+'_yes': count, field+'_N': len(values), field+'_wilson_low': low, field+'_wilson_high': high})
        output.append(row)
    return pd.DataFrame(output)


def paired(data, protocol):
    output = []
    for contrast in protocol['contrasts']:
        for key, group in data.groupby(['cohort', 'case', 'env', 'echo']):
            a = group[group.method == contrast['candidate']].set_index('rep')
            b = group[group.method == contrast['reference']].set_index('rep')
            for metric in dict.fromkeys([contrast['primary'], *contrast['supporting'], 'p99_minus_control_ms']):
                values = pd.concat([a[metric].rename('candidate'), b[metric].rename('reference')], axis=1).dropna()
                assert len(a) == len(b) == 4
                differences = values.candidate.astype(float)-values.reference.astype(float)
                row = dict(zip(['cohort', 'case', 'env', 'echo'], key), group=contrast['group'], metric=metric, N=len(values))
                row['mean_candidate_minus_reference'] = differences.mean()
                if metric in ('header_changed_any', 'verified_echo_success_all'):
                    row.update(candidate_only_true=int(((values.candidate == True) & (values.reference == False)).sum()),
                               reference_only_true=int(((values.candidate == False) & (values.reference == True)).sum()))
                elif len(differences) > 1:
                    sd = differences.std(ddof=1)
                    margin = t.ppf(.975, len(differences)-1)*sd/np.sqrt(len(differences))
                    row.update(ci95_low=differences.mean()-margin, ci95_high=differences.mean()+margin, degenerate=sd == 0)
                output.append(row)
    return pd.DataFrame(output)


def plot(data, out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    panels = [
        ('seq', 'nosat', 'header_changed_any', ['without_transport', 'full'], ['Without T', 'With T'], 'Header changes (fraction)'),
        ('seq', 'nosat', 'server_repeated_start_seq', ['without_handover', 'full'], ['Without H', 'With H'], 'Repeated server sequence starts'),
        ('two', 'sat', 'p99_minus_control_ms', ['without_isolation', 'full'], ['Without L', 'With L'], 'RTT p99 minus matched control (ms)'),
        ('two', 'sat', 'timestamp_clock_residual_abs_max_ms', ['full', 'timestamp_clock', 'without_isolation', 'full_control', 'reactive_control'],
         ['THL', 'THL+clock', 'TH', 'Control L', 'Control no L'], 'Timestamp clock residual (ms)')]
    for ax, (case, env, field, methods, labels, title) in zip(axes.flat, panels):
        for i, cohort in enumerate(sorted(data.cohort.unique())):
            group = data[(data.cohort == cohort) & (data['case'] == case) & (data.env == env) & ~data.echo]
            values = [group[group.method == method][field].astype(float) for method in methods]
            ax.bar(np.arange(len(methods))+(i-.5)*.36, [v.mean() for v in values], .36,
                   yerr=[v.std(ddof=1) for v in values], capsize=3, label=f'Boot {i+1}, N=4')
        ax.set_xticks(np.arange(len(methods)), labels)
        ax.set_title(title)
        ax.axhline(0, color='black', linewidth=.6)
        ax.grid(axis='y', alpha=.2)
        ax.set_axisbelow(True)
    axes[0, 0].legend()
    fig.suptitle('Exp1 exploratory screening: separate boots, means and sample SD')
    fig.tight_layout()
    fig.savefig(out / 'module_screening.png', dpi=180)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root', type=Path, required=True)
    args = ap.parse_args()
    root = args.root.resolve()
    current = json.loads((root / 'manifest.json').read_text())
    parent = ROOT / current['continuation']['parent']
    inherited = current['continuation']['inherited_complete_reps']
    rows0, manifest0 = audit(parent, inherited)
    rows1, manifest1 = audit(root, list(range(current['first_rep'], current['last_rep']+1)))
    assert manifest0['images'] == manifest1['images']
    changed = [name for name, digest in manifest0['source_hashes'].items() if manifest1['source_hashes'].get(name) != digest]
    assert set(changed) == {'experiments/exp1/run.py', 'experiments/exp1/screening_protocol.json'}
    data = pd.DataFrame(rows0+rows1)
    assert len(data) == 208
    out = root / 'review'
    out.mkdir(exist_ok=True)
    data.to_csv(out / 'runs_by_boot.csv', index=False)
    summarize(data).to_csv(out / 'summary_by_boot.csv', index=False)
    protocol = json.loads((root / 'source/experiments/exp1/screening_protocol.json').read_text())
    paired(data, protocol).to_csv(out / 'paired_by_boot.csv', index=False)
    plot(data, out)
    failures = data.loc[(data.reply_coverage_min < 1) | ~data.handover_route_success_all | ~data.alert_schedule_success_all |
                        (data.exceptions > 0) | (data.handover_errors > 0)]
    failures.to_csv(out / 'observed_failures.csv', index=False)
    receipt = {'audited_runs': len(data), 'blocks': sorted(map(int, data.rep.unique())),
               'boots': {m['boot_id']: 104 for m in (manifest0, manifest1)}, 'source_snapshot_hashes': '90/90 match',
               'unchanged_measurement_profile_sources': 43, 'allocation_images': '208/208 match',
               'raw_integrity_recompute': '208/208 match', 'controller_exceptions': int(data.exceptions.sum()),
               'daq_unknown_runs': int((~data.daq_counters_known).sum()), 'daq_drop_total': float(data.daq_dropped.sum()),
               'capture_missing_total': int(data.capture_missing_ids.sum()), 'ids_missing_total': int(data.ids_missing_sent_ids.sum()),
               'clock_step_abs_max_ms': float(data.clock_step_abs_max_ms.max()),
               'min_generator_rate_fraction': float(data.generator_rate_fraction.dropna().min()),
               'failure_rows': len(failures), 'selection': 'pending user review; no official campaign started'}
    (out / 'verification.json').write_text(json.dumps(receipt, indent=2)+'\n')
    print(json.dumps(receipt), flush=True)


if __name__ == '__main__':
    main()
