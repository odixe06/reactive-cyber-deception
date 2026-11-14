"""Offline analysis of full_campaign roots (continuation roots combined by complete block). Reads raw only."""
import argparse
import csv
import json
import math
from pathlib import Path
import statistics
import subprocess

from scipy import stats

from experiments.exp1_spe.a_isolation_analysis import application as a_application, network as a_network
from experiments.exp1_spe.content import application_report
from experiments.exp1_spe.ks import cell_report, handover_done
from experiments.exp1_spe.mqtt_witness_analysis import application as mqtt_application, network as mqtt_network
from experiments.exp1_spe.pilot_d_h2_campaign import ledger_checks
from experiments.exp1_spe.pilot_f_campaign import candidate_checks
from experiments.exp1_spe.ssh_content_analysis import run_pair as ssh_pair
from experiments.exp1_spe.ssh_content_campaign import app_checks
from experiments.exp1_spe.wire import run_pair as wire_pair
from rcd.netexp.analyze_exp1_tls import SERVER_PORT, analyse

PROTOCOL = json.loads(Path(__file__).with_name('full_protocol.json').read_text())
D_BRANCHES = {name for name, cfg in PROTOCOL['branches'].items() if cfg['honey_blob']}


def event_time(run, name):
    with (run / 'controller/events.csv').open() as fh:
        return next((float(row[0]) for row in csv.reader(fh) if len(row) > 1 and row[1] == name), None)


def server_times(run, port):
    out = subprocess.run(['tcpdump', '-nn', '-tt', '-r', str(run / 'a1.pcap'), f'tcp and src port {port}'],
                         capture_output=True, text=True, check=True).stdout
    return [float(line.split()[0]) for line in out.splitlines() if line]


def max_gap(times, lo, hi):
    window = [t for t in times if lo <= t <= hi]
    return max((b - a for a, b in zip(window, window[1:])), default=None) if len(window) > 1 else None


def gap_at_cut(red, ctl, proto):
    """Protocol metric: max server->attacker inter-arrival in [alert-0.2s, done+1s] minus same-offset control window (ms)."""
    alert, done = event_time(red, 'alert'), handover_done(red)
    rt, ct = server_times(red, SERVER_PORT[proto]), server_times(ctl, SERVER_PORT[proto])
    if alert is None or done is None or not rt or not ct:
        return {'verdict': 'N/A', 'reason': 'no alert/handover or empty flow'}
    shift = ct[0] - rt[0]
    r, c = max_gap(rt, alert - .2, done + 1), max_gap(ct, alert - .2 + shift, done + 1 + shift)
    return {'redirect_ms': None if r is None else 1000 * r, 'control_ms': None if c is None else 1000 * c,
            'delta_ms': None if r is None or c is None else 1000 * (r - c), 'alert_to_done_ms': 1000 * (done - alert)}


def relay_check(run):
    """A-mode relay: every error must be at/after the attacker's first FIN/RST on its tap, or after the tap's last packet
    when the capture stops before teardown (relay_end_revision)."""
    path = run / 'relay.jsonl'
    if not path.is_file():
        return {'verdict': 'N/A', 'reason': 'no source-IP relay'}
    rows = [json.loads(line) for line in path.read_text().splitlines()]

    def tap(expr):
        out = subprocess.run(['tcpdump', '-nn', '-tt', '-r', str(run / 'a1.pcap')] + ([expr] if expr else []),
                             capture_output=True, text=True, check=True).stdout
        return [float(line.split()[0]) for line in out.splitlines() if line]
    fins = tap('tcp[tcpflags] & (tcp-fin|tcp-rst) != 0 and src host 10.0.0.3')
    end, reference = (min(fins), 'attacker_fin_rst') if fins else (max(tap(''), default=None), 'tap_last_packet')
    errors = [row for row in rows if 'error' in row]
    early = [row for row in errors if end is None or row['t'] < end]
    return {'connections': sum('private_peer' in row for row in rows), 'errors': len(errors), 'errors_before_client_end': len(early),
            'end_reference': reference, 'ok': not early and not any('connect_error' in row or 'rejected_source' in row for row in rows)}


def migration(red):
    path = red / 'migrate.json'
    return json.loads(path.read_text().splitlines()[0]) if path.exists() else {'ok': False}


def primary_pair(red, ctl, proto):
    row = analyse(red, ctl)
    transfer = migration(red)
    row['migration_ok'] = transfer.get('ok', False)
    wire = wire_pair(red, ctl, proto) if handover_done(red) is not None else {'verdict': 'N/A'}
    checks = candidate_checks(row, wire)
    relay = relay_check(red)
    functional = {'migration_ok': row['migration_ok'], 'session_continues': bool(row['session_continues']),
                  'no_rst': row['rst_seen_by_attacker'] == 0, 'relay_teardown_only': relay.get('ok', True)}
    return {'d_rtt_ms': row.get('d_rtt_ms'), 'd_th_pct': row.get('d_th_pct'), 'checks': checks,
            'budget5_pass': all(checks[key] for key in ('migration_ok', 'session_continues', 'no_rst', 'signed_delta_rtt_le_3ms',
                                                       'abs_delta_th_le_2pct', 'legacy_retrans_lt_0_2pct')),
            'candidate_pass': all(checks.values()), 'functional': functional, 'functional_pass': all(functional.values()),
            'gap': gap_at_cut(red, ctl, proto), 'relay': relay, 'migrate': transfer, 'wire': wire}


def content_d_checks(app, ctl_app, branch):
    before, after = app.get('phases', {}).get('before', {}), app.get('phases', {}).get('after', {})
    checks = {'control_all_real': ctl_app.get('phases', {}).get('uncut', {}).get('real', 0) == ctl_app.get('terminal', -1),
              'real_before_cut': before.get('real', 0) > 0}
    if branch in D_BRANCHES:
        checks.update(honey_after_cut=after.get('honey', 0) > 0,
                      no_postcut_real_other_failed=all(after.get(key, -1) == 0 for key in ('real', 'other', 'failed')))
    else:
        checks['noD_positive_control_real_after_cut'] = after.get('real', 0) > 0
    return checks


def content_h2_pair(red, ctl, branch):
    base = primary_pair(red, ctl, 'h2')
    apps = {arm: application_report(run) for arm, run in (('redirect', red), ('control', ctl))}
    functional = {**{f'{arm}_ledger': all(ledger_checks(value).values()) for arm, value in apps.items()},
                  **content_d_checks(apps['redirect'], apps['control'], branch), 'migration_ok': base['checks']['migration_ok']}
    return {**base, 'functional': functional, 'functional_pass': all(functional.values()),
            'phases': apps['redirect'].get('phases')}


def content_ssh_pair(red, ctl, branch):
    network = ssh_pair(red, ctl)
    apps = {arm: application_report(run) for arm, run in (('redirect', red), ('control', ctl))}
    functional = {**network['functional_checks'], **{f'{arm}_app': all(app_checks(value).values()) for arm, value in apps.items()},
                  **content_d_checks(apps['redirect'], apps['control'], branch)}
    budgets = network.get('budget_checks', {'missing': False})
    return {'d_rtt_ms': network.get('d_rtt_ms'), 'd_th_pct': network.get('d_th_pct'), 'checks': budgets,
            'candidate_pass': all(budgets.values()), 'functional': functional, 'functional_pass': all(functional.values()),
            'gap': gap_at_cut(red, ctl, 'ssh'), 'relay': relay_check(red), 'phases': apps['redirect'].get('phases')}


def mqtt_pair(red, ctl):
    apps = {arm: mqtt_application(run) for arm, run in (('redirect', red), ('control', ctl))}
    network = mqtt_network(red, ctl)
    functional = {**network['checks'], 'application_and_control': all(all(value['checks'].values()) for value in apps.values())}
    budgets = network.get('budgets', {'missing': False})
    primary = network.get('primary', {})
    return {'d_rtt_ms': primary.get('d_rtt_ms'), 'd_th_pct': primary.get('d_th_pct'), 'checks': budgets,
            'candidate_pass': all(budgets.values()), 'functional': functional, 'functional_pass': all(functional.values()),
            'gap': gap_at_cut(red, ctl, 'mqtt'), 'relay': relay_check(red)}


def a_suite_pair(red, ctl, branch):
    app = a_application(red)
    ctl_app = a_application(ctl) if (ctl / 'meta.json').is_file() else None
    diverted = sum(app['roles'][role]['legit_diverted'] for role in app['roles'] if role.startswith('legit'))
    functional = {'redirect_expected': app['expected_branch_behavior']}
    if PROTOCOL['branches'][branch]['a_mode'] == 'noa':
        functional['noA_diverts_legit'] = diverted > 0
    else:
        functional['isolation'] = app['isolation_pass']
    network = a_network(red, ctl) if ctl_app else {}
    control = {'expected': bool(ctl_app and ctl_app['expected_branch_behavior']),
               'failed_checks': [key for key, value in (ctl_app or {}).get('global_checks', {}).items() if value is not True]}
    return {'functional': functional, 'functional_pass': all(functional.values()), 'control': control, 'legit_diverted': diverted,
            'roles': {role: {key: value[key] for key in ('after', 'honey_body_after', 'legit_diverted', 'relay_teardown_errors')}
                      for role, value in app['roles'].items()},
            'performance_descriptive': {role: {key: value.get(key) for key in ('d_rtt_ms', 'd_th_pct')} for role, value in network.items()}}


def pair(red, ctl, workload, branch):
    proto = PROTOCOL['workloads'][workload]['proto']
    if workload.startswith('primary_'):
        return primary_pair(red, ctl, proto)
    return {'content_h2': lambda: content_h2_pair(red, ctl, branch), 'content_ssh': lambda: content_ssh_pair(red, ctl, branch),
            'mqtt_witness': lambda: mqtt_pair(red, ctl), 'a_suite': lambda: a_suite_pair(red, ctl, branch)}[workload]()


def complete_runs(roots):
    """(block, workload, branch) -> (redirect, control) from complete blocks; a block measured twice is an error."""
    found = {}
    for root in roots:
        manifest = json.loads((root / 'manifest.json').read_text())
        done = set(json.loads((root / 'checkpoint.json').read_text())['complete_blocks'])
        for block, workload, branch, arm in manifest['plan']:
            if block not in done or arm != 'redirect':
                continue
            key = (block, workload, branch)
            if key in found:
                raise RuntimeError(f'Block measured in two roots: {key}')
            proto = PROTOCOL['workloads'][workload]['proto']
            found[key] = tuple(root / branch / workload / selected / f'{proto}_r{block}' for selected in ('redirect', 'control'))
    return found


def ci(values):
    values = [v for v in values if v is not None and math.isfinite(v)]
    if len(values) < 2:
        return {'n': len(values), 'mean': values[0] if values else None, 'sd': None, 'ci95': None}
    mean, sd = statistics.mean(values), statistics.stdev(values)
    half = stats.t.ppf(.975, len(values) - 1) * sd / math.sqrt(len(values))
    return {'n': len(values), 'mean': mean, 'sd': sd, 'ci95': [mean - half, mean + half]}


def wilson(k, n):
    if not n:
        return None
    z, p = 1.959963984540054, k / n
    centre, half = (p + z * z / (2 * n)) / (1 + z * z / n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [centre - half, centre + half]


def summarize(results):
    cells, ablation = {}, {}
    for (block, workload, branch), value in results.items():
        cells.setdefault((workload, branch), []).append((block, value))
    out = {}
    for (workload, branch), rows in sorted(cells.items()):
        rows.sort()
        values = [value for _, value in rows]
        entry = {'n': len(values), 'functional_pass': sum(v['functional_pass'] for v in values)}
        entry['functional_wilson95'] = wilson(entry['functional_pass'], len(values))
        if workload == 'a_suite':
            entry['control_expected'] = sum(v.get('control', {}).get('expected', False) for v in values)
        else:
            entry.update(d_rtt_ms=ci([v['d_rtt_ms'] for v in values]), d_th_pct=ci([v['d_th_pct'] for v in values]),
                         gap_delta_ms=ci([v['gap'].get('delta_ms') for v in values]),
                         candidate_pass=sum(v['candidate_pass'] for v in values))
            entry['candidate_wilson95'] = wilson(entry['candidate_pass'], len(values))
            if 'budget5_pass' in values[0]:
                entry['budget5_pass'] = sum(v['budget5_pass'] for v in values)
        out[f'{workload}/{branch}'] = entry
    for workload in PROTOCOL['workloads']:
        if workload == 'a_suite':
            continue
        full = dict(cells.get((workload, 'full'), []))
        for branch in PROTOCOL['branches']:
            if branch == 'full':
                continue
            other = dict(cells.get((workload, branch), []))
            blocks = sorted(set(full) & set(other))
            ablation[f'{workload}/full-{branch}'] = {
                metric: ci([None if full[b][key] is None or other[b][key] is None else full[b][key] - other[b][key] for b in blocks])
                for metric, key in (('d_rtt_ms', 'd_rtt_ms'), ('d_th_pct', 'd_th_pct'))}
            ablation[f'{workload}/full-{branch}']['abs_d_rtt_ms'] = ci([
                abs(full[b]['d_rtt_ms']) - abs(other[b]['d_rtt_ms']) for b in blocks
                if full[b]['d_rtt_ms'] is not None and other[b]['d_rtt_ms'] is not None])
            ablation[f'{workload}/full-{branch}']['gap_delta_ms'] = ci([
                full[b]['gap'].get('delta_ms') - other[b]['gap'].get('delta_ms') for b in blocks
                if full[b]['gap'].get('delta_ms') is not None and other[b]['gap'].get('delta_ms') is not None])
    return out, ablation


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--roots', type=Path, nargs='+', required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    runs = complete_runs([root.resolve() for root in args.roots])
    results = {}
    for (block, workload, branch), (red, ctl) in sorted(runs.items()):
        if not (red / 'meta.json').is_file():
            results[(block, workload, branch)] = {'functional_pass': False, 'candidate_pass': False, 'd_rtt_ms': None, 'd_th_pct': None,
                                                  'gap': {}, 'reason': 'redirect output missing; method failure retained'}
            continue
        results[(block, workload, branch)] = pair(red, ctl, workload, branch)
    summary, ablation = summarize(results)
    ks = {}
    if len(args.roots) == 1:
        for workload, spec in PROTOCOL['workloads'].items():
            if workload.startswith('primary_'):
                for branch in PROTOCOL['branches']:
                    base = args.roots[0].resolve() / branch / workload
                    ks[f'{workload}/{branch}'] = cell_report(base / 'redirect', base / 'control', spec['proto'])
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / 'analysis.json').write_text(json.dumps({'roots': [str(r) for r in args.roots], 'pairs': {
        '/'.join(map(str, key)): value for key, value in results.items()}, 'summary': summary, 'ablation_paired': ablation, 'ks': ks},
        indent=1, default=str))
    lines = ['# Full/ablation Exp1 encrypted — analysis', '', '| Workload/branch | N | Functional | Candidate | ΔRTT ms mean [CI95] | ΔTh % mean [CI95] | Δgap ms mean |',
             '|---|---:|---:|---:|---|---|---:|']
    fmt = lambda c: 'N/A' if not c or c['mean'] is None else (f"{c['mean']:.3f}" + (f" [{c['ci95'][0]:.3f};{c['ci95'][1]:.3f}]" if c['ci95'] else ''))
    for key, entry in summary.items():
        candidate = entry.get('candidate_pass', f"control {entry.get('control_expected')}/{entry['n']}")
        lines.append(f"| {key} | {entry['n']} | {entry['functional_pass']} | {candidate} | "
                     f"{fmt(entry.get('d_rtt_ms'))} | {fmt(entry.get('d_th_pct'))} | {fmt(entry.get('gap_delta_ms'))} |")
    lines += ['', '## Paired by block: full minus ablation', '', '| Workload/contrast | ΔRTT diff | |ΔRTT| diff | ΔTh diff | Δgap diff |', '|---|---|---|---|---|']
    for key, entry in ablation.items():
        lines.append(f"| {key} | {fmt(entry['d_rtt_ms'])} | {fmt(entry['abs_d_rtt_ms'])} | {fmt(entry['d_th_pct'])} | {fmt(entry['gap_delta_ms'])} |")
    (args.out / 'REPORT.md').write_text('\n'.join(lines) + '\n')


if __name__ == '__main__':
    main()
