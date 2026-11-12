# B1 replacement18 + audit120 — 2026-11-13

User chốt loại theo configured policy cap3,6→4,5GHz, không loại readback nhích nhỏ.
Chọn bảo thủ thay toàn bộ18 lượt continuation cũ bị guard cuối từ chối;
không khẳng định cả18 bị drift trong measurement. Raw cũ giữ tại chỗ, trial ngoàiN.
[Disposition](rerun_disposition.json). Giữ102/block1–17 ở
[parent](../baseline_b1_kernel43_3600_20261112/README.md), chỉ chạy18/block18–20.

Job `rcd-exp1-spe-replace18-audit120-20261113`, supervisor5890, deliveryqueue;
[log](pipeline.log), [pipeline](pipeline.py), [auditor](audit_completion.py).
Job succeeded2026-11-13T01:50:03+07:00/exit0; marker cuối xác nhận đo/analysis/
cleanup và replay120raw/60metricpairs/60wirepairs/KS3/raw-sourceSHA/CI/report.
Không retry khi anomaly, không mở full/ablation; mọi method/performance/KS failure giữ.
**Hoàn tất baseline đo/audit.** [Raw2242checks](raw_audit.json),
[numericPASS](numeric_audit.json), [completionverification](final_verification.json).
N20 mọi ô;3100rawSHA/73source đã kiểm lại sau job. H2 thất bại budget vẫn giữ.

Preflight actualPASS:AC1/Performance/cap3600/rootexclusiveCPU2–7/RAM9GiB/swap0/
budget/images/kernel7.0.0-43. Boot mới607b8eb5-33d2-43b4-a733-651bf81632dc.
Rehash3100raw cũ khớp; parent102/source73 verified;334 testsPASS.
Chỉ scheduler baseline_campaign.py/run.py khác parent, guard helperAST/workerexact
đã kiểm. `--allow-reboot` yêu cầu fullprofile giữ, IRQaffinitydistribution khớp;
withinboot guard giữexact. IRQ158/159 đổiánhxạ, deviceidentitybootcũkhôngđủ,
user đã chấp nhận quy tắc distribution; không coi đây là cách ly tuyệt đối.
Guard `measurement_end` bổ sung trước analysis; `campaign_end` giữ nguyên sauanalysis.
[Preflight/hash](prefix_reverification.json), compatibility ở resume_compatibility.json.

[Báo cáo](AUDITED_REPORT.md), [summary](summary.csv), [outcomes](outcomes.csv),
[byboot](by_boot.csv), [wire](wire_summary.csv); N20, mỗi lượt là đơn vị, mean±sampleSD/CI95%.
B1 CRIU tái dựng, không sourceTLSbenchmark tácgiả. KSdescriptive/no gate.
Không observer/MSS/MTU/queue intervention; MQTT không mặc nhiên mã hóa.
