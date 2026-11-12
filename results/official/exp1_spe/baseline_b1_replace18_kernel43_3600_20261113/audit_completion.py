"""Independent raw replay of replacement18 + retained102; no traffic or retries."""
import argparse
from collections import Counter
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
from scipy.stats import t, binomtest
from experiments.exp1_spe.baseline_campaign import verify_parent_raw, verify_parent_sources, verify_continuation_profile
from experiments.exp1_spe.ks import cell_report, handover_done
from experiments.exp1_spe.wire import run_pair as wire_pair
from rcd.netexp.analyze_exp1_tls import analyse


def read(path):
    return json.loads(path.read_text())


def write(name, data):
    (OUT / name).write_text(json.dumps(data, indent=2, default=lambda x: x.item()) + '\n')


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as fh:
        for block in iter(lambda: fh.read(2**20), b''):
            h.update(block)
    return h.hexdigest()


def iso(seconds):
    return datetime.fromtimestamp(seconds).astimezone().isoformat()


def freeze_raw(parent):
    inventory = {}
    for base in (parent, OUT):
        for folder in base.iterdir():
            if folder.name in ('redirect', 'control') or folder.name.startswith('admission_'):
                for path in folder.rglob('*'):
                    if path.is_file():
                        inventory[str(path.relative_to(ROOT))] = digest(path)
    write('audited_raw_hashes.json', inventory)
    return inventory


def raw_audit():
    manifest = read(OUT / 'manifest.json')
    parent = Path(manifest['parent'])
    verify_parent_raw(parent)
    verify_parent_sources(parent, manifest['source_hashes'])
    checks, timeline = [], []

    def check(name, condition):
        checks.append({'check': name, 'pass': bool(condition)})
        if not condition:
            raise RuntimeError('Raw audit rejected: ' + name)

    for name, expected in manifest['source_hashes'].items():
        check('source ' + name, digest(ROOT / name) == expected == digest(OUT / 'source' / name))
    verify_continuation_profile(read(parent / 'manifest.json'), manifest, allow_reboot=True)
    for base in (parent, OUT):
        frozen = read(base / 'manifest.json')
        check(base.name + ' same protocol/images/kernel/python/limits', all(
            frozen[key] == manifest[key] for key in
            ('protocol', 'images', 'kernel', 'python', 'measurement_limits')))
    mapping = read(OUT / 'combined_run_map.json')
    check('120 unique mapped runs', len(mapping) == len(set(mapping.values())) == 120)
    policy = read(OUT / 'source/experiments/exp1/host_policy.json')
    budget = read(OUT / 'background_budget_campaign_start.json')
    resources = {'/rcd-controller': ('2', 2 * 2**30), '/rcd-lab': ('4-7', 6 * 2**30),
                 '/rcd-ids': ('4-7', 2**30)}
    counts = Counter()
    for arm in ('redirect', 'control'):
        for proto in ('ssh', 'h2', 'mqtt'):
            for rep in range(1, 21):
                base = parent if rep <= 17 else OUT
                name = f'{proto}_r{rep}'
                run, admission = base / arm / name, base / f'admission_{arm}_{name}'
                label = f'{arm}/{name}'
                link = OUT / 'combined' / arm / name
                check(label + ' lineage', link.is_symlink() and link.resolve() == run.resolve()
                      and mapping[str(link.relative_to(OUT))] == str(run))
                required = ('meta.json', 'a1.pcap', 'controller/events.csv', 'controller/samples.csv',
                            'allocation.json', 'allocation_before_workload.json', 'startup.json',
                            'cpu_lock.json', 'host_samples.csv', 'client.log', 'lab_stdout.txt')
                check(label + ' artifacts', all((run / p).is_file() and (run / p).stat().st_size for p in required))
                meta = read(run / 'meta.json')
                check(label + ' meta', meta['proto'] == proto and isinstance(meta['client_exit'], int)
                      and meta['seconds'] == 60 and meta['h2_streams'] == 16 and meta['duplex_rate'] is True)
                for filename in ('allocation_before_workload.json', 'allocation.json'):
                    allocation = read(run / filename)
                    check(label + ' ' + filename, set(allocation) == set(resources) and all(
                        (allocation[k]['cpuset'], allocation[k]['memory'], allocation[k]['memory_swap'], allocation[k]['image'])
                        == (cpus, memory, memory, manifest['images'][k]) for k, (cpus, memory) in resources.items()))
                startup = read(run / 'startup.json')
                check(label + ' startup', all(x['running'] for x in startup.values()) and
                      startup['/rcd-controller']['command'] == ['ryu-manager', '--default-log-level', '30',
                          '--ofp-tcp-listen-port', '6653', 'rcd_controller.app'])
                expected_profile = read(base / 'manifest.json')['resource_profile']
                check(label + ' CPU lock within boot', read(run / 'cpu_lock.json') == expected_profile
                      == read(admission / 'cpu_lock.json'))
                for phase in ('before', 'after'):
                    check(label + ' policy ' + phase, read(admission / f'host_policy_{phase}_workload.json') == policy)
                    actual = read(admission / f'background_budget_{phase}_workload.json')
                    check(label + ' budget ' + phase, all(actual[k] == budget[k] for k in ('cpu_max', 'cpus', 'io_max')))
                wait = read(admission / 'runtime_wait.json')
                check(label + ' admission', wait['status'] == 'ready' and wait['measured_c'] <= 80
                      and wait['stable_s'] >= 10 and wait['elapsed_s'] <= 900)
                check(label + ' no rejection', not any((folder / f).exists() for folder in (run, admission)
                      for f in ('environment_invalid.json', 'thermal_abort.json')))
                invocation = read(admission / 'invocation.json')
                argv = invocation['argv']
                def value(flag):
                    return argv[argv.index(flag) + 1]
                check(label + ' argv', invocation['exit_code'] == 0 and value('--protos') == proto
                      and value('--reps') == str(rep) and value('--seconds') == '60'
                      and value('--out') == str(base / arm) and value('--h2-streams') == '16'
                      and value('--h2-max-requests') == '100000'
                      and value('--config') == f"experiments/exp1_spe/baseline/{'controller' if arm == 'redirect' else 'control'}.yaml"
                      and '--duplex-rate' in argv and '--mqtt-criu-compat' in argv
                      and '--script' not in argv and '--fq-pacing' not in argv and '--honey-blob' not in argv
                      and (rep <= 17 or value('--start-rep') == str(rep)))
                check(label + ' workload exit', name + ': exit=0' in (admission / 'runner.log').read_text())
                samples = pd.read_csv(admission / 'host_samples.csv')
                temp = pd.to_numeric(samples.cpu_package_temp_millideg, errors='coerce') / 1000
                check(label + ' thermal guard', len(samples) > 0 and temp.notna().all() and temp.max() <= 98)
                events = pd.read_csv(run / 'controller/events.csv')
                check(label + ' control has no handover', arm != 'control' or not (events.event == 'handover_done').any())
                cap = subprocess.run(['capinfos', '-c', str(run / 'a1.pcap')], capture_output=True, text=True)
                check(label + ' PCAP readable', cap.returncode == 0)
                counts[arm + '/' + proto] += 1
                receipt = admission / 'host_policy_after_workload.json'
                timeline.append({'run': label, 'root': str(base), 't_start': meta['t_start'], 't_end': meta['t_end'],
                                 'client_exit': meta['client_exit'],
                                 'policy_after_mtime': receipt.stat().st_mtime, 'temp_max_c': float(temp.max()),
                                 'sample_cpu2_freq_max_khz': float(samples.cpu2_freq_khz.max())})
    check('N20 every arm/protocol', len(counts) == 6 and all(n == 20 for n in counts.values()))
    for phase in ('campaign_start', 'measurement_end', 'campaign_end'):
        check(phase + ' host policy', read(OUT / f'host_policy_{phase}.json') == policy)
    check('campaign completion', read(OUT / 'completion_audit.json')['status'] == 'PASS')
    states = json.loads(subprocess.check_output(['docker', 'inspect', 'rcd-controller', 'rcd-ids', 'rcd-lab'], text=True))
    check('containers stopped/no OOM', all(not x['State']['Running'] and not x['State']['OOMKilled'] for x in states))
    hashes = freeze_raw(parent)
    last_after = max(row['policy_after_mtime'] for row in timeline)
    end_time = (OUT / 'host_policy_campaign_end.json').stat().st_mtime
    write('raw_audit.json', {'status': 'PASS', 'campaign_acceptance': 'PASS',
          'run_count': 120, 'retained_parent_runs': 102, 'new_runs': 18, 'counts': dict(counts),
          'checks': checks, 'raw_files_hashed': len(hashes), 'timeline': timeline,
          'last_workload_end': iso(max(row['t_end'] for row in timeline)),
          'last_matching_after_policy': iso(last_after), 'matching_campaign_end_policy': iso(end_time),
          'unobserved_gap_seconds': end_time - last_after, 'policy_diff': [],
          'continuous_frequency_policy_recording': False,
          'limitation': 'Endpoint policies and final guard pass. No continuous policy telemetry; transient changes between reads cannot be excluded. New boot IRQ distribution checked, within-boot profile exact.',
          'containers_stopped': True, 'oom': False, 'auto_retry': False})
    print('RAW120_REPLACEMENT_AUDIT_PASS', flush=True)


def same(a, b):
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return (math.isnan(a) and math.isnan(b)) or math.isclose(a, b, rel_tol=1e-10, abs_tol=1e-10)
    return a == b


def numeric_audit():
    raw = read(OUT / 'raw_audit.json')
    assert raw['status'] == 'PASS' and raw['run_count'] == 120
    artifact_hashes = read(OUT / 'artifact_hashes.json')
    assert all(digest(OUT / name) == expected for name, expected in artifact_hashes.items()), 'campaign artifacts changed'
    expected_rows = {row['run']: row for row in read(OUT / 'metrics.json')}
    expected_wire, expected_ks = read(OUT / 'wire.json'), read(OUT / 'ks.json')
    view = OUT / 'combined'
    rows, wires, scores = [], {}, {}
    for proto in ('ssh', 'h2', 'mqtt'):
        for rep in range(1, 21):
            name = f'{proto}_r{rep}'
            red, control = view / 'redirect' / name, view / 'control' / name
            row = analyse(red, control)
            migrate = red / 'migrate.json'
            row['migration_ok'] = json.loads(migrate.read_text().splitlines()[0]).get('ok', False) if migrate.exists() else False
            assert same(row, expected_rows[name]), 'metric mismatch ' + name
            rows.append(row)
            wires[name] = wire_pair(red, control, proto) if handover_done(red) is not None else {
                'verdict': 'N/A', 'reason': 'no handover_done; outcome retained'}
            assert same(wires[name], expected_wire[name]), 'wire mismatch ' + name
            print('NUMERIC_PAIR_PASS', name, flush=True)
        scores[proto] = cell_report(view / 'redirect', view / 'control', proto) if all(
            handover_done(view / 'redirect' / f'{proto}_r{rep}') is not None for rep in range(1, 21)) else {
            'verdict': 'N/A', 'reason': 'at least one missing handover_done; no silent removal of failed runs'}
        assert same(scores[proto], expected_ks[proto]), 'KS mismatch ' + proto
        print('KS_CELL_PASS', proto, flush=True)
    write('audited_metrics.json', rows)
    write('audited_wire.json', wires)
    write('audited_ks.json', scores)
    by_boot, wire_stats = [], []
    for proto in ('ssh', 'h2', 'mqtt'):
        for segment, reps in (('parent_boot', range(1, 18)), ('replacement_boot', range(18, 21))):
            selected = [row for row in rows if row['proto'] == proto
                        and int(row['run'].rsplit('r', 1)[1]) in reps]
            for field in ('d_rtt_ms', 'd_th_pct'):
                values = pd.to_numeric(pd.Series([row.get(field) for row in selected]), errors='coerce').dropna()
                by_boot.append({'proto': proto, 'segment': segment, 'metric': field, 'n': len(values),
                                'mean': values.mean(), 'sd': values.std(ddof=1)})
        for arm in ('redirect', 'control'):
            values = pd.Series([wires[f'{proto}_r{rep}'].get(f'retrans_{arm}', {}).get('pct')
                                for rep in range(1, 21)], dtype=float).dropna()
            wire_stats.append({'proto': proto, 'arm': arm, 'n': len(values),
                               'overlap_pct_mean': values.mean(), 'overlap_pct_sd': values.std(ddof=1)})
    pd.DataFrame(by_boot).to_csv(OUT / 'by_boot.csv', index=False)
    pd.DataFrame(wire_stats).to_csv(OUT / 'wire_summary.csv', index=False)
    stats, intervals = [], []
    for proto in ('ssh', 'h2', 'mqtt'):
        group = pd.DataFrame([row for row in rows if row['proto'] == proto])
        for field in ('rtt_pre_ms', 'rtt_post_ms', 'd_rtt_ms', 'th_pre_mbps', 'th_post_mbps',
                      'd_th_pct', 'retrans_pct', 'migrate_s'):
            values = pd.to_numeric(group.get(field, pd.Series(dtype=float)), errors='coerce').dropna()
            n, mean, sd = len(values), float(values.mean()), float(values.std(ddof=1))
            half = float(t.ppf(.975, n - 1) * sd / np.sqrt(n)) if n > 1 else float('nan')
            stats.append({'proto': proto, 'metric': field, 'n': n, 'mean': mean, 'sd': sd,
                          'ci95_low': mean - half, 'ci95_high': mean + half})
        outcomes = {'migration_failure': ~group.migration_ok, 'session_failure': ~group.session_continues,
                    'RST_seen': group.rst_seen_by_attacker > 0,
                    'delta_RTT_gt_3ms': group.reindex(columns=['d_rtt_ms']).d_rtt_ms > 3,
                    'abs_delta_Th_gt_2pct': group.reindex(columns=['d_th_pct']).d_th_pct.abs() > 2}
        for name, values in outcomes.items():
            hits, n = int(values.sum()), len(values)
            field = {'delta_RTT_gt_3ms': 'd_rtt_ms', 'abs_delta_Th_gt_2pct': 'd_th_pct'}.get(name)
            unavailable = int(pd.to_numeric(group.reindex(columns=[field])[field], errors='coerce').isna().sum()) if field else 0
            ci = binomtest(hits, n).proportion_ci(method='wilson')
            intervals.append({'proto': proto, 'outcome': name, 'hits': hits, 'n': n,
                              'unavailable': unavailable, 'rate': hits / n,
                              'ci95_low': ci.low, 'ci95_high': ci.high})
    pd.DataFrame(stats).to_csv(OUT / 'summary.csv', index=False)
    pd.DataFrame(intervals).to_csv(OUT / 'outcomes.csv', index=False)
    hashes = read(OUT / 'audited_raw_hashes.json')
    assert all(digest(ROOT / name) == expected for name, expected in hashes.items()), 'raw changed during audit'
    manifest = read(OUT / 'manifest.json')
    assert all(digest(ROOT / name) == expected == digest(OUT / 'source' / name)
               for name, expected in manifest['source_hashes'].items()), 'source changed during audit'
    write('numeric_audit.json', {'status': 'PASS', 'metrics_pairs': 60, 'wire_pairs': 60,
          'KS_cells': 3, 'raw_runs': 120, 'raw_hashes_reverified': len(hashes),
          'campaign_acceptance': 'PASS', 'traffic_rerun': True, 'replacement_runs': 18, 'retained_runs': 102,
          'independent_estimator': False, 'validation': 'Frozen estimators replayed from raw; values compared recursively; paired run-level Student-t CI and Wilson intervals.'})
    lines = ['# Baseline B1 mã hóa — hoàn tất audit120', '',
             '102 lượt/block1–17 giữ +18 lượt/block18–20 chạy thay; N20 mỗi ô, 3 giao thức ×2 arm.',
             '18 lượt continuation cũ bị guard cuối từ chối giữ tại chỗ, trial ngoài N theo user; không chọn theo performance/KS.',
             'Raw/provenance, policy trước/sau, measurement_end/campaign_end và cleanup PASS. Frozen estimators replay độc lập từ raw khớp 60 cặp metric, 60 cặp wire và KS3.', '',
             '| Proto | N | ΔRTT ms mean ± SD [CI95%] | ΔTh % mean ± SD [CI95%] | Migration/session/RST failures |',
             '|---|---:|---|---|---|']
    for proto in ('ssh', 'h2', 'mqtt'):
        formatted = []
        for metric in ('d_rtt_ms', 'd_th_pct'):
            s = next(s for s in stats if s['proto'] == proto and s['metric'] == metric)
            formatted.append(f"{s['mean']:.4f} ± {s['sd']:.4f} [{s['ci95_low']:.4f}, {s['ci95_high']:.4f}]")
        failures = [next(s['hits'] for s in intervals if s['proto'] == proto and s['outcome'] == key)
                    for key in ('migration_failure', 'session_failure', 'RST_seen')]
        lines.append(f"| {proto} | 20 | {formatted[0]} | {formatted[1]} | {'/'.join(map(str, failures))} |")
    lines += ['', 'KS descriptive:500 bulk payload IPI post handover, matched control offset; empirical p from control-control null, alpha0,10. Không KS pass/fail. Wilson detection CI dùng chung controls nên không bảo đảm độc lập giữa lượt.', '',
              '| Proto | Median D | Detection /20 | Wilson CI95% |', '|---|---:|---:|---|']
    for proto, score in scores.items():
        if score.get('verdict') == 'N/A':
            lines.append(f'| {proto} | N/A | N/A /20 | N/A |')
            continue
        hits = sum(p <= .10 for p in score['run_p'])
        lines.append(f"| {proto} | {np.median(score['d']):.4f} | {hits}/20 | [{score['ci95'][0]:.4f}, {score['ci95'][1]:.4f}] |")
    lines += ['', 'ΔRTT/ΔTh so từng matched control, không so trực tiếp p của bài. Ngưỡng budget:ΔRTT≤3ms,|ΔTh|≤2%,legacy exact-seq retrans<0,2%,no RST/session tiếp tục. Migration/session/RST báo riêng; KS không gate.',
              'Mọi wrapper exit0; client exit giữ nguyên ở raw_audit.json/timeline. SSH có timeout60s chủ động nên124 không tự coi lỗi harness. Session tiếp tục là tiêu chí PCAP đến gần workload end và không RST, không phải kiểm nội dung ứng dụng.',
              'H2 giảm throughput vẫn là outcome B1, không loại hoặc retry tới pass. Giả thuyết MSS/queue được đo bằng probe riêng; campaign không có socket observer để xác nhận mọi lượt.',
              'Legacy exact-seq retrans và corrected byte-overlap khác định nghĩa/window; wire.json ghi riêng. Zero attacker overlap không loại trừ upstream drop/retrans.',
              'CI Student-t tính trên20 paired deltas, không pool packet/protocol; hai boot (17+3 matched block)/cùng host, campaign gián đoạn; CI không mô tả mọi host/run tương lai.',
              'Artifact:raw_audit.json,numeric_audit.json,summary.csv,outcomes.csv; raw nằm hai root theo combined_run_map.json. Hai H2 block18 cũ trial ngoài N.',
              'B1 CRIU tái dựng, không có source TLS benchmark tác giả; SSH-in-TLS/H2 TLS, MQTT QoS0 không mặc nhiên mã hóa. KS mô tả, không gate. Endpoint policy không loại trừ transient giữa readback; IRQ identity boot cũ thiếu, user chấp nhận phân bố affinity tương đương.']
    lines += ['', '| Proto | Byte-overlap B1 % mean ± SD (N) | Control % mean ± SD (N) |',
              '|---|---:|---:|']
    for proto in ('ssh', 'h2', 'mqtt'):
        values = [next(row for row in wire_stats if row['proto'] == proto and row['arm'] == arm)
                  for arm in ('redirect', 'control')]
        formatted = [f"{row['overlap_pct_mean']:.4f} ± {row['overlap_pct_sd']:.4f} ({row['n']})" for row in values]
        lines.append(f'| {proto} | {formatted[0]} | {formatted[1]} |')
    lines += ['', 'Chi tiết:summary.csv đầy đủ8 metric; outcomes.csv có số thiếu, không tính N/A thành pass; by_boot.csv tách17/3 cặp; wire_summary.csv dùng định nghĩa overlap tại tap. KS controls dùng chung giữa boot nên chỉ mô tả.']
    (OUT / 'AUDITED_REPORT.md').write_text('\n'.join(lines) + '\n')
    print('EXP1_SPE_BASELINE120_REPLACEMENT_AUDITED_COMPLETE', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw-only', action='store_true')
    parser.add_argument('--numeric-only', action='store_true')
    args = parser.parse_args()
    if not args.numeric_only:
        raw_audit()
    if not args.raw_only:
        numeric_audit()
