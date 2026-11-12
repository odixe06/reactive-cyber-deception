"""Offline paired analysis of the audited six-root, twenty-block cohort."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from scipy.stats import t

sys.path.insert(0, str(Path.cwd()))
from experiments.exp1.report_screening import wilson

root = Path(__file__).resolve().parent
receipt = json.loads((root / 'completion_audit.json').read_text())
assert receipt['status'] == 'PASS' and receipt['checked_runs'] == 840
data = pd.DataFrame(json.loads((root / 'audit_recomputed_metrics.json').read_text()))
assert len(data) == 840
exceptions = sum((Path(row.source_root) / row.run / 'controller_stdout.txt').read_text().count(
    'Traceback (most recent call last)') for row in data.itertuples())
lookup = data.set_index(['source_root', 'run'])
maps = {r: json.loads((Path(r) / 'control_map.json').read_text()) for r in data.source_root.unique()}
data['p99_minus_control_ms'] = [
    row.rtt_p99_worst_client - lookup.loc[(row.source_root, maps[row.source_root][row.run]), 'rtt_p99_worst_client']
    if row.run in maps[row.source_root] else np.nan for row in data.itertuples()]
identity = {'arm', 'case', 'env', 'rep', 'run', 'source_root', 'boot_id', 'segment', 'echo_probe', 'method'}
booleans = {'handover_route_success_all', 'alert_schedule_success_all', 'header_changed_any',
            'verified_echo_success_all', 'daq_counters_known'}
metrics = [c for c in data if c not in identity]
cells = ['case', 'env', 'echo_probe']
assert all(len(g) == 20 for _, g in data.groupby(['method'] + cells))
assert not data.capture_missing_ids.any() and not data.ids_missing_sent_ids.any()
data.to_csv(root / 'campaign_run_metrics.csv', index=False)

aggregates, rates, contrasts, discordances = [], [], [], []
for scope, strata in [('combined', []), ('by_boot', ['boot_id']), ('by_segment', ['segment'])]:
    groups = ['method'] + cells + strata
    for key, group in data.groupby(groups, sort=True):
        row = dict(zip(groups, key), scope=scope, N_runs=len(group))
        for metric in metrics:
            values = pd.to_numeric(group[metric], errors='coerce').dropna()
            row.update({metric + '_mean': values.mean(), metric + '_sd': values.std(ddof=1),
                        metric + '_n_valid': len(values)})
        aggregates.append(row)
        for metric in sorted(booleans):
            values = group[metric].dropna().astype(bool)
            low, high = wilson(int(values.sum()), len(values))
            rates.append(dict(zip(groups, key), scope=scope, metric=metric, yes=int(values.sum()),
                              known=len(values), unknown=len(group)-len(values),
                              wilson95_low=low, wilson95_high=high))
    for key, group in data.groupby(cells + strata, sort=True):
        full = group[group.method == 'full'].set_index('rep')
        for method in ('without_transport', 'without_handover', 'without_isolation'):
            ablation = group[group.method == method].set_index('rep')
            assert full.index.sort_values().equals(ablation.index.sort_values())
            for metric in metrics:
                pair = pd.concat([ablation[metric].rename('ablation'), full[metric].rename('full')], axis=1)
                known = pair.dropna()
                base = dict(zip(cells + strata, key), scope=scope, method=method, metric=metric,
                            n_pairs=len(known), missing_pairs=len(pair)-len(known))
                if metric in booleans:
                    a, f = known.ablation.astype(bool), known.full.astype(bool)
                    discordances.append(dict(base, both_true=int((a & f).sum()), both_false=int((~a & ~f).sum()),
                                             ablation_true_full_false=int((a & ~f).sum()),
                                             ablation_false_full_true=int((~a & f).sum())))
                    continue
                delta = pd.to_numeric(known.ablation) - pd.to_numeric(known.full)
                mean, sd = delta.mean(), delta.std(ddof=1)
                margin = t.ppf(.975, len(delta)-1) * sd / np.sqrt(len(delta)) if len(delta) > 1 else np.nan
                contrasts.append(dict(base, mean_ablation=pd.to_numeric(known.ablation).mean(),
                                      mean_full=pd.to_numeric(known.full).mean(),
                                      difference_ablation_minus_full=mean, paired_sd=sd,
                                      ci95_low=mean-margin, ci95_high=mean+margin,
                                      degenerate=len(delta) > 1 and sd == 0))
pd.DataFrame(aggregates).to_csv(root / 'ablation_aggregate.csv', index=False)
pd.DataFrame(rates).to_csv(root / 'ablation_rates.csv', index=False)
pd.DataFrame(contrasts).to_csv(root / 'ablation_paired_contrasts.csv', index=False)
pd.DataFrame(discordances).to_csv(root / 'ablation_paired_discordance.csv', index=False)

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

labels = [(c, e) for c in ('one', 'two', 'seq') for e in ('nosat', 'sat')]
methods = [('full', 'Full'), ('without_transport', 'No T*'),
           ('without_handover', 'No H'), ('without_isolation', 'No L')]
fig, axes = plt.subplots(1, 3, figsize=(16, 4.8))
for ax, metric, title in zip(axes, ('rtt_p99_worst_client', 'ctrl_cpu_mean', 'backend_duplicate_executions'),
                           ('RTT p99 (ms)', 'Controller CPU (% of one logical CPU)', 'Duplicate request receptions')):
    for i, (method, label) in enumerate(methods):
        values = [data[(data.method == method) & ~data.echo_probe & (data['case'] == c) & (data.env == e)][metric]
                  for c, e in labels]
        ax.bar(np.arange(6)+(i-1.5)*.2, [v.mean() for v in values], .2,
               yerr=[v.std(ddof=1) for v in values], capsize=2, label=label)
    ax.set_xticks(np.arange(6), [c+'\n'+e for c, e in labels])
    ax.set_title(title, fontsize=10)
    ax.grid(axis='y', alpha=.2)
    ax.set_axisbelow(True)
axes[0].legend(fontsize=8)
fig.suptitle('Exp1 paired ablations: N=20/cell; mean +/- sample SD across runs')
fig.tight_layout()
fig.savefig(root / 'ablation.png', dpi=180)
fig.savefig(root / 'ablation.pdf')
plt.close(fig)

lines = ['# Exp1 plaintext — ablation chính thức N20/cell', '',
         '840 lượt/20 matched blocks, 6 segment qua 4 boot; 420 ablation +140 fresh full reference +280 controls. '
         'Không nhập pilot hoặc full280 cũ. 105 raw partial ngoài N được giữ ở trial.', '',
         '[Raw re-audit PASS](completion_audit.json), [lineage](continuation_receipt.json), '
         '[metric từng lượt](campaign_run_metrics.csv), [PNG](ablation.png), [PDF](ablation.pdf).', '',
         'Mean±sampleSD theo lượt; two-attacker vẫn N=1. CI95% Student-t paired của ablation−full '
         'cùng rep/case/env/probe. Boolean dùng Wilson theo cell và paired discordance; '
         'không dùng Wilson biên làm CI hiệu ứng. N/A giữ unknown; CI suy biến được đánh dấu trong CSV. '
         'Nhiều endpoint/tham chiếu chung: phân tích exploratory, không tuyên bố kiểm định confirmatory.', '',
         'Boot N4/N7/N5/N4; segment N4/N5/N2/N3/N2/N4. '
         'IRQ crossboot theo policy đã chốt; guard trong boot exact. '
         '59 source chung giữ nguyên; scheduler root1 chỉ khác allowlist continuation ablation, '
         'đã kiểm exact diff. T* gồm T+Clock, không suy ra đóng góp Clock riêng.', '',
         '## Correctness và transport', '',
         '| Nhánh | Route /140 | Alert /140 | Echo-ID /20 | Header đổi /140 | Backend thiếu | Nhận dư | Reply-ID sai | RST |',
         '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
for method, label in methods:
    group = data[data.method == method]
    total = lambda field: int(group[field].fillna(0).sum())
    lines.append(f'| {label} | {total("handover_route_success_all")} | {total("alert_schedule_success_all")} | '
                 f'{total("verified_echo_success_all")} | {total("header_changed_any")} | '
                 f'{total("backend_missing_total")} | {total("backend_duplicate_executions")} | '
                 f'{total("reply_id_mismatches")} | {total("rst_seen")} |')
lines += ['', 'Tổng140 gồm6 primary cells và echo probe; là số đếm mô tả. Wilson tính riêng N20/cell, '
          'không giả định140 lượt độc lập qua case trong cùng block.', '', '## Timing và tài nguyên', '',
          '| Case | Nhánh | p99 ms mean±SD | Δp99 với own control ms mean±SD | CPU% mean±SD | RSS MiB mean±SD |',
          '|---|---|---:|---:|---:|---:|']
for c, e in labels:
    for method, label in methods:
        group = data[(data.method == method) & ~data.echo_probe & (data['case'] == c) & (data.env == e)]
        fmt = lambda f: f'{group[f].mean():.3f}±{group[f].std(ddof=1):.3f}'
        lines.append(f'| {c}/{e} | {label} | {fmt("rtt_p99_worst_client")} | '
                     f'{fmt("p99_minus_control_ms")} | {fmt("ctrl_cpu_mean")} | {fmt("ctrl_rss_max")} |')
lines += ['', '## Hiệu ứng paired chính', '',
          '| Nhóm bỏ | Case | Metric | N pairs | Ablation−full | CI95% |', '|---|---|---|---:|---:|---|']
primary = {'without_transport': ['post_missing_timestamp_fraction'],
           'without_handover': ['backend_duplicate_executions'],
           'without_isolation': ['ctrl_cpu_mean', 'rtt_p99_worst_client', 'p99_minus_control_ms']}
for row in contrasts:
    if row['scope'] != 'combined' or row['echo_probe'] or row['metric'] not in primary[row['method']]:
        continue
    lines.append(f'| {row["method"]} | {row["case"]}/{row["env"]} | {row["metric"]} | '
                 f'{row["n_pairs"]} | {row["difference_ablation_minus_full"]:.3f} | '
                 f'[{row["ci95_low"]:.3f}, {row["ci95_high"]:.3f}]'
                 + (' (suy biến)' if row['degenerate'] else '') + ' |')
lines += ['', '## Dữ liệu đầy đủ và giới hạn', '',
          '[Mean±SD/N combined/by boot/by segment](ablation_aggregate.csv); '
          '[Wilson rates/unknown](ablation_rates.csv); [paired CI mọi metric](ablation_paired_contrasts.csv); '
          '[paired Boolean discordance](ablation_paired_discordance.csv). '
          'Bao gồm metric T*/Clock/H/L, controls, raw/own-control timing và CPU/RAM. '
          'Control của noL là reactive, các nhánh còn lại dùng full control; '
          'own-control-adjusted contrast trừ hai loại control khi so noL với full.', '',
          'Độ phủ PCAP/IDS và DAQ/PPS đã audit. Không loại admitted method failures. '
          'Duplicate execution là proxy số request được backend nhận, không chứng minh side effect nghiệp vụ. '
          'Header signature không phải mọi dấu vết fingerprint; một workload không chứng minh mọi ứng dụng. '
          'Thời điểm/boot/source scheduler khác được ghi rõ; paired within-block giảm nhiễu, '
          'không chứng minh không còn ảnh hưởng tải/nhiệt/LLC/DRAM. '
          'Thermal chỉ phục vụ operational audit, không nằm bảng/plot chính thức.', '']
lines += ['## Diễn giải đóng góp và tradeoff', '',
          'T*: bỏ nhóm làm header signature đổi ở140/140 lượt, full0/140. '
          'Giữ T* để giảm dấu vết transport; contrast gộp T+Clock không xác nhận Clock riêng. '
          'Không quy N/A timestamp thành clock residual bằng0.', '',
          'H: bỏ nhóm tạo240 lần backend nhận request dư, full0; vẫn20/20 echo-ID đúng '
          'và không thiếu request. Giữ H vì loại replay dư trong pipeline, '
          'không tuyên bố echo-ID fail khi H-off hoặc side effect nghiệp vụ đã xảy ra.', '',
          'L: có tải, bỏ nhóm tăng CPU từ2.66–3.31% lên61.95–62.59% một logical CPU '
          'và thêm≈4000 PacketIn/s. Giữ L vì lợi ích tài nguyên rõ. '
          'Tradeoff: full có p99 cao hơn noL≈3.60–4.19ms; '
          'own-control-adjusted full cao hơn≈0.15–0.52ms, CI khác0 ởone/seq trong phân tích exploratory. '
          'Không kết luận L cải thiện latency hay deception chỉ từ tiết kiệm CPU.', '',
          f'Controller traceback ghi nhận: {exceptions}; outcomes complete/exit0: '
          f'{receipt["all_outcomes_complete_exit0"]}. '
          'Các lựa chọn trên là kết luận từ workload đã đo; không thay source/config hoặc chạy thêm cohort.', '']
(root / 'REPORT.md').write_text('\n'.join(lines))
(root / 'report_receipt.json').write_text(json.dumps({
    'status': 'PASS', 'runs': len(data), 'N_per_cell': 20, 'paired_unit': 'rep/case/env/echo_probe',
    'report_script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    'controller_tracebacks': exceptions,
    'raw_audit_sha256': hashlib.sha256((root / 'completion_audit.json').read_bytes()).hexdigest()}, indent=2)+'\n')
print('EXP1_ABLATION_REPORT_READY', flush=True)
