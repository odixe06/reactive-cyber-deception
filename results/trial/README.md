# Lượt chạy thử: không phải kết quả chính thức

Mọi lần chạy sai kỹ thuật hoặc chỉ để thử đều nằm ở đây, xếp theo thí nghiệm, rồi theo đợt. Kết quả chính thức: [../official/](../official/README.md). Số liệu và bàn luận về các đợt thử: [docs/results-trial.md](../../docs/results-trial.md).

| Thư mục | Thí nghiệm | Thời gian | Sai / thử điều gì |
|---|---|---|---|
| `exp1/interrupted_for_git_20261024/` | Exp1 `two_nosat_r6` | 2026-10-24 ~01:34 | Service vừa sang lượt 6 khi dừng để commit/push theo user; workload trong container kết thúc sau khi NTP đã bật lại, host monitor bị ngắt. Giữ toàn bộ lượt trong trial; campaign sẽ chạy lại. Lý do tại `interruption.json` |
| `exp4/host_load_20261024/`, `exp1/host_load_20261024/`, `exp1_tls/host_load_20261024/`, `exp1_tls_ctrl/host_load_20261024/` | 5 phép đo user chỉ định | chuyển 2026-10-24 | Bản gốc CPU host 21–35 %: Exp4 one_nosat/one_sat r2, Exp1 seq_sat r2, TLS mqtt r3, TLS control h2 r3. Đã chạy thay đúng tham số, có probe đồng hồ; 97 file gốc khớp SHA-256. Chi tiết [kết quả](../../docs/results.md), manifest `results/logs/measurement_20261024/rerun_manifest.json` |
| `exp4/background_probe_20261024/` | Exp4 không bão hòa, 1 lần | 2026-10-24 00:53–00:54 | Thử cấu hình campaign cũ khi task nền vẫn chạy; CPU host 2.49 %, ΔRTT 1.731 ms. **Không hợp lệ để thay lượt chính thức**: probe phát hiện bước nhảy giờ +1.001 / +1.189 s dù clocksource đúng. So 5 lượt cũ: `comparison.csv`; điều kiện: `conditions.json` |
| `exp1_tls/clock_diag_20261024/` | Chẩn đoán đồng hồ WSL, không chạy workload | 2026-10-24 | A–B–A: NTP bật có nhảy, tắt 90 s không nhảy, bật lại lại nhảy (`summary.json`). Probe tắt NTP 120 s đầu chưa chờ ổn định: không nhảy nhưng tốc độ lệch −0.424 %. Chi tiết/kiểm sau ổn định: [findings](../../docs/findings.md) |
| `exp1/pre_audit/` | Exp1 không mã hóa (Fig. 4) | 2026-10-20 → 21 | Cấu hình **trước khi rà soát** độ trung thành: 300 gói, bắt tay honey lúc cắt, 3 lần/cấu hình. `smoke/`: dò tham số bão hòa |
| `exp1/pre_clockfix/` | Exp1 không mã hóa | 2026-10-22 02:xx → 07:14 | Cấu hình chính thức, 13–14 lượt, nhưng **đồng hồ WSL nhảy +2–4 s mỗi ~35 s** (clocksource `tsc`): `rtt_max` ~1.8 s, outlier ΔRTT |
| `exp2/pre_audit/` | Exp2 (Fig. 5, KVM) | 2026-10-20 → 21 | Trước rà soát: VM 512 MiB, async + blocking, 400 gói |
| `exp2/pre_clockfix/` | Exp2 | 2026-10-22 | Cấu hình chính thức, 13 lượt, dính nhảy giờ |
| `exp4/pre_audit/` | Exp4 (Fig. 8, Pi 4) | 2026-10-20 → 21 | Trước rà soát |
| `exp4/pre_clockfix/` | Exp4 | 2026-10-22 | Cấu hình chính thức, 13 lượt, dính nhảy giờ |
| `exp3/pre_audit/` | Exp3 (Fig. 6) | 2026-10-20 → 21 | Corpus **v1** (PII 43 % số từ → SS tối đa ~0.64), model ngoài bài (Qwen3, Mistral) |
| `exp3/kaggle_nbcheck/` | Exp3 (tự host) | 2026-10-22 | Kiểm notebook Kaggle gpt-oss trước khi push, không có kết quả |
| `exp1_tls/pre_audit/smoke/` | Exp1 mã hóa (Table 2) | 2026-10-21 | Smoke trước khi có cơ chế chuyển phiên: phiên đứt trên honey |
| `exp1_tls/criu_smoke/` | Exp1 mã hóa | 2026-10-22 | Smoke **CRIU** 3 giao thức (phiên tiếp tục), đo trước/sau trong cùng lần chạy |
| `exp1_tls/criu_pre_clockfix/` | Exp1 mã hóa | 2026-10-22 03:xx → 07:14 | 13 lượt CRIU; cửa sổ trước/sau trong cùng lần chạy (sai: cửa sổ trước còn slow-start) + nhảy giờ |
| `exp1_tls/ctrl_pre_clockfix/` | Exp1 mã hóa | 2026-10-22 23:40 | 5 lần **đối chứng** (alert chỉ ghi) Mininet, để so với CRIU; dính nhảy giờ |
| `exp1_tls/vm_pre_clockfix/`, `vm_ctrl_pre_clockfix/` | Exp1 mã hóa | 2026-10-23 00:15 → 01:03 | 5 cặp **live migration VM** (profile basic) + đối chứng VM; dính nhảy giờ |
| `exp1_tls/vm_lowjitter_ctrl_pre_clockfix/` | Exp1 mã hóa | 2026-10-23 01:1x | 3 lần đối chứng VM profile lowjitter (idle=poll, 2 vCPU, vhost) để đo nhiễu; dính nhảy giờ |
| `exp1_tls/clock_diag/` | Exp1 mã hóa | 2026-10-23 01:30 → 10:20 | Chẩn đoán "đứng" 3 s mỗi 35 s → tìm ra nhảy giờ; `freeze_test/h2_r*` chạy sau khi đổi clocksource (đã sạch) |
| `exp1_tls/t2_clean/` | Exp1 mã hóa | 2026-10-23 10:30 → 12:50 | So sánh **sau khi sửa đồng hồ**, 5 lượt: `criu` vs `ctrl`, `vm` (lowjitter) vs `vm_ctrl`, `vm_basic` vs `vm_basic_ctrl` → chọn VM basic + đối chứng (`compare_*.txt`, `*/compare.csv`) |
| `exp1/host_load/`, `exp1_tls/host_load/`, `exp1_tls_ctrl/host_load/`, `exp2/host_load/`, `exp4/host_load/` | Exp1, Exp1 mã hóa, Exp2, Exp4 | 2026-10-23 13:1x (Exp2 r1–r2), 16:35 → 16:54 (lượt 6) | Lượt chính thức bị **tải nền trên host** (phân tích/vẽ chạy song song với campaign, CPU host 17–81 % so với 1–17 % bình thường): Exp2 KPI#2 11.8–17.2 s so với 7–10 s. Đã chạy lại (Exp2 r1–r2) hoặc campaign sẽ chạy lại (lượt 6) |
