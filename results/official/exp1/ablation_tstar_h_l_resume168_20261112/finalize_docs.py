"""Record verified completion; never publish a pending scientific audit as PASS."""
import datetime
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent
rel = str(root.relative_to(Path.cwd()))
audit = json.loads((root / 'completion_audit.json').read_text())
report = json.loads((root / 'report_receipt.json').read_text())
assert audit['status'] == report['status'] == 'PASS'
assert audit['checked_runs'] == report['runs'] == 840
now = datetime.datetime.now().astimezone().isoformat(timespec='seconds')
job = 'rcd-exp1-ablations-resume168-20261112'
state_path = Path('/home/odixe/.codex/long-jobs/jobs') / job / 'state.json'
state = json.loads(state_path.read_text())
assert state['status'] == 'succeeded' and state['exit_code'] == 0
hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in root.iterdir()
          if p.name in ('REPORT.md', 'ablation.png', 'ablation.pdf', 'completion_audit.json',
                        'campaign_run_metrics.csv', 'ablation_aggregate.csv', 'ablation_rates.csv',
                        'ablation_paired_contrasts.csv', 'ablation_paired_discordance.csv',
                        'audit_completion.py', 'report_ablation.py')}
(root / 'completion_artifact_hashes.json').write_text(json.dumps(hashes, indent=2)+'\n')
(root / 'campaign_receipt.json').write_text(json.dumps({
    'status': 'PASS', 'checked_runs': 840, 'N_per_cell': 20, 'trial_imports': 0,
    'scientific_audit': 'completion_audit.json', 'report': 'REPORT.md',
    'completed_at': state['completed_at'], 'verified_at': now,
    'lineage': audit['lineage'], 'artifact_hashes': 'completion_artifact_hashes.json'}, indent=2)+'\n')
readme = root / 'README.md'
old = readme.read_text()
readme.write_text(f'''# Hoàn tất ablation840 — {now}

Job `{job}` succeeded/exit0/marker lúc11:15:59 UTC+7 ngày2026-11-12.
Raw **840 lượt/20 block/N20 mỗi cell** re-audit PASS qua6root; source/config/CLI/images/
resources/policy/budget/DAQ/PPS/invocation/integrity và metric lưu khớp.
Outcomes840exit0;3containers stopped/OOMfalse.105rawpartial cũ giữtrial ngoàiN.

[Báo cáo/CI/tradeoff](REPORT.md),[PNG](ablation.png),[PDF](ablation.pdf),
[raw audit](completion_audit.json),[receipt](campaign_receipt.json),
[hashes](completion_artifact_hashes.json),[log audit](raw_audit.log).
Freshfull140 thuộc riêngcohortablation; khônggộpfull280cũ.
T*/H có đóng góp transport/replay;L giảmCPU nhưngp99 cao hơn noL.
Kết luận chi tiết và giới hạn ở REPORT; không launch thêmworkload.

Phần chuẩn bị/launch dưới giữ làm lịch sử.

'''+old)

p = Path('docs/results.md')
s = p.read_text()
start, end = s.index('Ablation:'), s.index('## Full Exp1 plaintext')
summary = f'''## Ablation Exp1 plaintext — hoàn tất 2026-11-12

**840 lượt/20 matched blocks, N20/cell raw re-audit PASS** qua6root:
168+210+84+126+84+168. 420 ablation +140 fresh full reference +280 controls.
60 snapshot/root verified;59 measurement source chung khớp, scheduler root1 chỉ khác
allowlist continuation đã kiểm exact. CLI/config/images/allocation/resources/policy/
budget/DAQ/PPS/invocation/integrity/metric lưu khớp;840 outcomes exit0;
PCAP/IDS missing ID0,DAQ drop0. 105 raw partial trial ngoài N giữ nguyên.
Boot N4/N7/N5/N4, segment N4/N5/N2/N3/N2/N4; paired cùng rep/case/env/probe.

| Nhánh | Header đổi /140 | Backend nhận dư | Echo-ID /20 | CPU có tải %mộtcore |
|---|---:|---:|---:|---:|
| Full T*+H+L | 0 | 0 | 20 | 2,66–3,31 |
| Bỏ T* | 140 | 0 | 20 | 2,59–3,23 |
| Bỏ H | 0 | 240 | 20 | 2,53–3,27 |
| Bỏ L | 0 | 0 | 20 | 61,95–62,59 |

Mọi nhánh route/alert140/140, backend missing/reply-ID mismatch/RST0.
Giữ T* giảm dấu vết metadata, H loại replay dư, L giảm CPU/≈4000 PacketIn/s.
**Tradeoff L:** full p99 cao hơn noL3,60–4,19ms dưới tải;
own-control-adjusted cao hơn0,15–0,52ms (CI exploratory khác0 ởone/seq).
Không kết luận L cải thiện latency/deception; T* không cô lập Clock riêng.
Duplicate là proxy log nhận, không chứng minh side effect nghiệp vụ.

[Report mean±SD/N/pairedCI/Wilson/bootstrata](../{rel}/REPORT.md),
[raw audit](../{rel}/completion_audit.json),
[PNG](../{rel}/ablation.png),[receipt](../{rel}/campaign_receipt.json).
Fresh full reference không nhập full280 cũ; chưa đo official Exp1 mã hóa.
Job xong/stack dừng; [trạng thái](operation/handover.md).

'''
s = s[:start]+summary+s[end:]
s = s.replace('Cầnablation đểchốtmodulegiữ.', 'Đónggópnhóm đãkiểm bằngablation ởtrên.')
s = s.replace('fullfresh280hoàntất,sẽphânrãbằngablation.', 'fullfresh280 vàablation840 đãhoàntất,chi tiết ởtrên.')
p.write_text(s)

p = Path('docs/findings.md')
s = p.read_text(); title = '# Phát hiện đã kiểm chứng\n'
finding = f'''
## Ablation20/cell: lợi ích từng nhóm và tradeoffL — 2026-11-12

Raw840/6segment/4boot auditPASS. NoT* làm header đổi140/140 so full0;
noH nhận request dư240 so0 nhưng vẫn20/20 echo-ID đúng;
noL CPU sat61,95–62,59% so full2,66–3,31%, thêm≈4000 PacketIn/s.
Full p99 sat cao hơn noL3,60–4,19ms; own-control-adjusted cao hơn0,15–0,52ms.
L có lợi ích pipeline về CPU, không có lợi ích latency trong các case đo.
Không suy Clock riêng từ T* hoặc side effect nghiệp vụ từ duplicate proxy.
[CI/Wilson/mean±SD/N/byboot/raw vàgiớihạn](../{rel}/REPORT.md).
'''
assert s.startswith(title); p.write_text(title+finding+s[len(title):])

p = Path('results/classification.json'); registry = json.loads(p.read_text())
for entry in registry['official_campaigns']:
    if entry['root'] == rel:
        entry.update(status='complete_scientific_raw_audit_pass', job_status='succeeded',
                     completed_at=state['completed_at'], verified_at=now,
                     combined_raw_audited_runs=840, combined_N_per_cell=20,
                     new_complete_runs_raw_audited=168, raw_audit_pending=False,
                     raw_audit='completion_audit.json', report='REPORT.md',
                     paired_analysis='ablation_paired_contrasts.csv', remaining_planned_runs=0)
        entry['boot_analysis'] = 'boot N4/N7/N5/N4; segment N4/N5/N2/N3/N2/N4; paired within each rep'
    elif entry['root'] == 'results/official/exp1/ablation_tstar_h_l_resume252_20261112':
        entry['continued_in'] = rel
p.write_text(json.dumps(registry, indent=2)+'\n')
p = Path('results/official/README.md'); s = p.read_text()
s = s.replace('Root6 running168/block17–20;672/N16 audited giữ, target840; actualpreflightPASS/queue/stopanomaly',
              'Hoàn tất840/N20 qua6root rawauditPASS; pairedCI/Wilson/byboot/report/PNG;105partialtrialngoàiN')
p.write_text(s)
p = Path('docs/operation/restart.md'); s = p.read_text()
start, end = s.index('Baseline/full hiện hành'), s.index('Sau reboot, khi stack dừng')
s = s[:start]+'''Baseline280/full280/ablation840 đã hoàn tất raw audit và báo cáo;
stack dừng, không còn lượt Exp1 plaintext cần resume.
Root/receipt/report ở [bàn giao](handover.md); không tựlaunch cohort mới.

'''+s[end:]; p.write_text(s)
p = Path('experiments/exp1/README.md'); s = p.read_text()
needle = '## Thiết kế và thứ tự\n'
s = s.replace(needle, needle+'\nBaseline280/full280/ablation840 đãrawauditPASS; '
              '[báo cáoablation](../../'+rel+'/REPORT.md).\n', 1); p.write_text(s)
p = Path('docs/decisions.md'); s = p.read_text()
s = s.replace('Jobresume168 đãlaunch; stop anomaly đầu/khôngretry, không dừngjobkhác; completion phải audit840/pairedCI',
              'Jobresume168 hoàn tất; combined840 rawauditPASS/pairedCI/Wilson/report; khônglaunch thêm')
p.write_text(s)
p = Path('docs/operation/session-log.md'); s = p.read_text(); title = '# Nhật ký phiên\n'
entry = f'''
## {now} — completion168, re-audit840PASS, pairedablationreport

Job `{job}` succeeded11:15:59/exit0/marker; artifact8406rootverified,
3containersstopped/OOMfalse. Re-auditraw840/integrity/metrics/snapshot60/config/
CLI/images/allocations/resources/policy/budget/DAQ/PPS/invocationPASS.
Firstroot scheduler chỉthêmallowlistcontinuation,exactdiffverified; methodsourcegiữ.
AuditCSVcheckvướngNone/NaN; sửa normalizemissing,khôngđổiN/A/metric,
rerunauditPASS; failurelogs giữ. 105partialtrialngoàiN,khônglọcmethodfailures.
Report20/cell/pairedStudentt95%/Wilson/discordance/bootN4/7/5/4 vàsegmentN4/5/2/3/2/4,
PNG/PDF/CSV/hashreceiptđãlưu. NoT*headerđổi140so0;noHduplicate240so0;
noLCPUsat≈62%so≈3%,nhưngfullp99caohơn3,60–4,19ms,khônggiấu hồiquy.
Docs/registry/handovercậpnhật; khôngtraffic/jobmới,khôngcầnviệctay.
'''
assert s.startswith(title); p.write_text(title+entry+s[len(title):])
Path('docs/operation/handover.md').write_text(f'''# Bàn giao — {now}

## Trạng thái dừng

Exp1 plaintext **đã hoàn tất**: baseline280,full280,ablation840 đều raw auditPASS,
córeport. Khôngtraffic/jobđo/analysiscủaphiênnàychạytiếp;3containersstopped/OOMfalse.
Job `{job}` succeeded11:15:59ngày2026-11-12/exit0/marker;
notification đãxửlý bằngrawaudit840 vàreport. Khôngrelaunch từnotificationlặp.
State `{state_path}`;log [{rel}/pipeline.log](../../{rel}/pipeline.log).

## Artifact chính

- [Reportablation/mean±SD/N/CI/Wilson/tradeoff/byboot](../../{rel}/REPORT.md),
  [rawaudit840](../../{rel}/completion_audit.json),
  [receipt](../../{rel}/campaign_receipt.json),
  [hashes](../../{rel}/completion_artifact_hashes.json),
  [PNG](../../{rel}/ablation.png),[PDF](../../{rel}/ablation.pdf).
- 6root168+210+84+126+84+168=840,20matchedblock; bootN4/N7/N5/N4,
  segmentN4/N5/N2/N3/N2/N4.105partialrawngoàiNgiữtrial,khôngxóa/import.
- [Baseline](../../results/official/exp1/paper_baseline_kernel43_3600_resume_20261110/REPORT.md),
  [fullsobaseline](../../results/official/exp1/full_thl_clock_kernel43_3600_20261110/REPORT.md).
  Freshfullreference140 thuộc riêngablation,khônggộpfull280cũ.
- Kếtquả/chọnnhóm/tradeoff ở [results](../results.md),[findings](../findings.md).
  Source/config/workload/metric giữ; chưađổiimplementation sauphântích.

## Bước tiếp

Yêucầu chạybaseline/hoàntấtplaintext hiện tại đãxong; khôngcònrep cầnresume.
Chờuserchỉđịnh experiment/task tiếp. Exp1mãhóa/Exp2–4khôngtựlaunch;
historicaltrialkhôngtựpromote. Nếuuserchạynetworkcampaignmới saureboot,
setup5lệnh/actualcompatibility theo [runbook](../runbook.md).

## Việc tay

Khôngcầnthao tác thêm. Cóthểtắtmáy; khôngcần giữ Docker/session chạytiếp.
Runtimepolicy3,6GHz/CPUlock/budget chưarestore; khôngtựđổi profile host.
Snapshot `/run` chỉdànhboot hiện tại,khôngreplay saureboot.
''')
print('EXP1_ABLATION_DOCS_FINALIZED', now)
