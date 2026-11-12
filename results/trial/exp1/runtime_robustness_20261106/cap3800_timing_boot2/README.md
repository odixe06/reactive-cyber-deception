# Diagnostic timing 3,8 GHz — hoàn tất 2026-11-06 20:33 UTC+7

12cặp (6/case),24selected observations:18 từ9pairbootcũ +6 từ3pairbootmới. Giữ25raw gồm singleton cũ không dùng trongpair. Khôngpair nàoqua reboot;không nhậpofficial.

Audit24raw:recompute integrity/metrics khớp;khôngtimeout/replyloss/capture/IDS/DAQdrop;allocation/images/CPUlock/CLI/16policy/source snapshots đúng. ParentcheckpointSHA khớp. Stressor và3containers đãdừng trướclôtiếp.

Chênh lệch =100×(geometric mean paired ratio challenge/background−1). CI95% bootstrap10000 trên logratio theo cặp,seed20261106;biênkhóatrước±1%.

| Case | Metric | Chênh lệch % | CI95% % | Trong±1% |
|---|---|---:|---|---|
| one | RTTmean | -0.123 | [-0.419, +0.186] | Có |
| one | RTTp99 | -0.490 | [-1.257, +0.257] | Chưa |
| one | Throughput request/s | +0.123 | [-0.186, +0.421] | Có |
| two | RTTmean | -0.268 | [-0.442, -0.094] | Có |
| two | RTTp99 | -0.295 | [-1.040, +0.472] | Chưa |
| two | Throughput request/s | +0.261 | [+0.080, +0.435] | Có |

4/6endpoint đạt±1%;2p99CI chưa nằmtrọnbiên. Đây khônglà bằngchứng bịchậm 1,26%:p99CI vượtbiên phíaâm (challenge thấp hơn background),không phải phía RTT tăng. Không đổi sangkiểmđịnh mộtphía saukhixemkếtquả. Khôngchốtprofile hoặc gọi thermal-state là phầntrăm mất hiệu năng.

Giới hạn:N6/2boot,ngẫu nhiên hóa theo cặp trongboot nhưng boot-level effects vẫn còn;proxyCPU/RAM không mọi loại tác vụ trìnhduyệt/IDE. Không tự suy baseline/full/ablation chắc chắn không nhiễu từ controlscreen này.

[Audit](audit.json),[raw metrics từnglượt](audited_runs.csv),[pairedreport](sensitivity.json).

Userđãchọnlô xácnhận mới N8/case trongmộtboot,32lượt tại [`../cap3800_confirmation8/`](../cap3800_confirmation8/). Báo riêng,khônggộpN6 hoặcretrytớiđạt;giữguard98 vàbiên±1%. Chỉdữliệuvậnhànhtrial,khôngkếtquả nhiệt/throttlingofficial.
