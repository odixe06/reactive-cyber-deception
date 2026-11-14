# Bàn giao — 2026-11-14 09:50 (full/ablation Exp1 mã hóa, dừng phiên tắt máy)

## Task hiện hành

User 2026-11-13/14: kiểm cải tiến/tiêu chí rồi full+ablation Exp1 mã hóa trả lời
"chuyển attacker victim→honey mà attacker không phát hiện?". Quyết định: [decisions](../decisions.md)
(hàng "Dọn đĩa…", "Full/ablation Exp1 mã hóa", "Tiếp Exp1 mã hóa sau A preflight").
Nhánh full/noO/noD/noA; primary 20/cell, suite 5/cell; bỏ P; **bỏ pilot** (preflight đủ căn cứ).
[Protocol](../../experiments/exp1_spe/full_protocol.json) (gồm `analysis_revision_20261114`, `launch_gate_revision_20261114`),
[driver](../../experiments/exp1_spe/full_campaign.py), analyzer `experiments/exp1_spe/full_analysis.py`.

## Trạng thái lúc dừng

- Không job nào chạy; container rcd-* đã stop.
- Preflight 56/56 đạt — [findings](../findings.md) (mục "Preflight full/ablation"),
  [report](../../results/trial/exp1_spe/full_preflight_kernel43_3600_20261114/analysis/REPORT.md).
- Campaign `results/official/exp1_spe/full_ablation_kernel43_3600_20261114/` **dừng 09:22 ENOSPC**:
  block 1–3 hoàn tất (222 lượt, `checkpoint.json`), block 4 dở → loại nguyên block. [Incident](incidents.md).
- Đĩa root: trống 48 GB sau khi xóa `results/trial/exp1_tls` (SHA khớp backup 30/10).
  Nối tiếp cần ~88 GB (472 lượt b4–20, ~0,19 GB/lượt) + biên → **cần ≥95 GB trống**.
- Source hiện hành = source đã hash trong campaign (`<root>/source/`); **không sửa** `lab/`, `experiments/exp1*`,
  `rcd/netexp`, `controller/` trước khi nối tiếp (continuation phải cùng source).
- Thay đổi chưa commit (user chưa yêu cầu).

## Việc tiếp — thứ tự

1. Giải phóng thêm ≥47 GB (xong khi `df -h /` báo Avail ≥95G). Cách: backup raw trial chưa backup
   (vd `results/trial/exp1_spe/*` ~33 GB, `results/trial/exp1/*`) lên Release private rồi xóa local sau khi kiểm SHA,
   hoặc user chuyển dữ liệu ngoài dự án. Không xóa raw chưa có bản sao kiểm SHA.
2. Sau reboot: 5 lệnh setup tại [runbook](../runbook.md) rồi agent kiểm readback.
3. Nối tiếp: root mới, cùng protocol/source:
   `OUT=results/official/exp1_spe/full_ablation_resume4_kernel43_3600_<ngày>; mkdir -p $OUT && systemd-inhibit --what=sleep:idle --why="RCD Exp1 SPE full campaign" python -B -u -m experiments.exp1_spe.full_campaign --phase campaign --start-block 4 --out $OUT > $OUT/pipeline.log 2>&1`
   (~22 giờ; xong khi log có `EXP1_SPE_FULL_CAMPAIGN_COMPLETE`).
4. Phân tích: `python -m experiments.exp1_spe.full_analysis --roots <root_b1-3> <root_resume4> --out <root_resume4>/analysis`.
5. Audit/report: full vs ablation paired theo block; full vs B1/120 mô tả. Ghi results.md, registry, findings.

## Việc tay

- Quyết định nguồn giải phóng ~47 GB (bước 1): cho agent backup+xóa trial nào, hoặc tự chuyển dữ liệu ngoài dự án.
- Sau khi bật máy: chạy 5 lệnh setup [runbook](../runbook.md), báo agent.
- Lúc đo: cắm sạc, không chạy GPU/tải nặng.
