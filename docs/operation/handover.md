# Bàn giao — 2026-10-26 23:09 UTC+7

User yêu cầu rà tiêu chí chưa đạt, phân tích dựa kinh nghiệm rồi chạy trial
khắc phục. Hoàn tất đợt15lượt mạng; không có job tiếp tục, containerlab/IDS/
controller đã dừng. Dockerdaemon giữ. Không cần thao tác tay hiện tại.

## Đã thực hiện

1. [Bảng tiêu chí/nguyên nhân](../analysis/performance-root-causes.md): tách
   chưađạtKS/throughput/Exp3baseline khỏi chưa tương đương CPU/RAM/Pi;
   không coi diagnostic3ms khi sat là acceptancepaper. Exp2boot đã dưới mốc
   hình nhưng blockingpause còn, ACKsplitofficial trước vẫn giữ.
2. [ICMP processprofile](../../results/trial/exp4/icmp_process_profile_20261026/README.md):
   đủ3nhánh×3, clockOK. Cache+pingCPUlab527.15%mộtcore (ping~514.75%),
   cache+hping3:15.66% (hping~10.83%); rate2000→1968echo/s/IP84B.
   Cache6/6đủ120reply/alert100/cut101/0retrans, control0/3 giữloss116/120/120.
   Jitter/IDSCPU không tốt đồng đều, scopePC; giữtrial.
3. [TLS fixedendpointBBR](../../results/trial/exp1_tls/public_bbr_20261026/README.md):
   đủCUBIC/BBRmỗi1redirect+2control, clockOK, backend migrateok/0RST/retrans.
   Th49.734Mbps/delta0% vs47.490/delta−.020729%; KSfail156/171 vs125/163.
   Repeatcontrolcũngfail152/171 vs125/164; Dmedianrepeat lớn hơn primary.
   BBRgiảmDtrongscoutnhưngThgiảm/N1/orderconfound; giữtrial, khôngpromote.
4. 80tests pass2.67s, runner/analyzerrunexit0. RawPCAP localignored, SHA trong
   evidence_manifest.json63/42file; sourceđầu/source_final tách giữ.
   Lỗi setupPYTHONPATH và reportnumpyserialization giữ log/đãsửa; không chạy
   lại mạng để sửa báo cáo. Khôngsự cố suspend/mạng ngoài cần ghi đợt này.

## Source / tái lập

- `scripts/run_icmp_process_profile_20261026.py`, summarycùngtênprefixedsummarize:
  PIDCPU(starttime để tránhreuse), cgroupsampler, 3armxoay; hpingpayload56B
  injectrõràng, defaultflood0Bgiữ để không đổi nhữngtrialcũ.
- `scripts/run_public_bbr_trial_20261026.py` và summarize_public_bbr:
  --bbr-public-only chỉfront/a1namespace; frontprivate cũngBBR, backendrestore
  giữCUBIC. DiagnosticD/quantiles/lag1 bêncạnhprimarykhôngđổi.
- NativeUbuntu7.0.0-38/tsc, không đổiNTP/clocksource. Python
  `/home/odixe/Tools/miniconda3/envs/rcd/bin/python`, chạy scripts vớiPYTHONPATH=.
- Official trước giữ nguyên: Exp2ACK N3, Exp3hybridLlama/gpt/Qwen2×1000;
  Gemini baselineđủ, constrainedpilotđãchấm/khôngchọn. Không sinh/chấm lặp.

## Bước tiếp theo, theo bằng chứng

1. TLS: nhiều repeatcontrol/capturepoint theo cùngworkload để tách nềnnhiễu;
   giữ500IPI/minp/ngưỡng. Hoàn tất khi báo allwindows/pairedD/Th/session và
   có N độc lập; cần tác giả đặc tả sampling để gọi tương đương Table2.
   Không fullBBR chỉ vìpminlớnhơn; restorebindcũ chưa cóloopquynguyênnhân.
2. ICMP: matched achievedrate +timingdistribution, thêm normal/no-redirect
   cùng nguồn phát; giảm generatorcost nhưng không tăngjitter, đoDAQcountersthật.
   Chưa cócallstackspin, chỉsource+PIDcanthiệphỗtrợ. KhôngclaimPiCPU/RAM.
3. Exp3: trialriêngvalidator type/entity/crossdocdiversity, kiểmPHONE và giữ
   Fakercontrol/holdout; đủFC/CC/SS rồi mớichọn. JSONschema đãkhôngđạtđồngđều.
4. Exp2: tăngN rootACK/modeblocking_ack nếu chạycampaign; không trộncohortWSL/
   mask/repack/native. Pausecoldboot cần chính sáchkhác (async từngcutmuộn);
   prewarm/snapshot phải trialngoàibài, không tựđổi faithful thànhđạt.

User xácnhận không cóPi4/4GB, tiếpPC/cgroup và côngkhaigiới hạn. Giánđoạn ngoài
hệthống nếu có chỉghi [incidents](incidents.md), không lẫn failurekỹthuật.
ChốtGit/validation cuối xem [session-log](session-log.md). CONTEXT là chỉmục;
checkpoint50%/trướccompact đã cập nhật trong phiên.
