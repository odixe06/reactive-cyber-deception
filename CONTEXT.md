# CONTEXT — chỉ mục dự án

Đọc theo thứ tự; mỗi loại thông tin có một nguồn chính. Chỉ mở phần cần cho task.

1. [Bàn giao](docs/operation/handover.md) — task/job đang chạy, bước tiếp, việc tay.
2. [Kết quả hiện hành](docs/results.md), [registry](results/classification.json) — campaign nào đã audit, N, failures và giới hạn; [official index](results/official/README.md).
3. [Quyết định](docs/decisions.md) — yêu cầu hiện hành; [bài học](docs/lessons-learned.md), [findings](docs/findings.md) khi chẩn đoán.
   [Rà full Exp1 mã hóa](docs/analysis/exp1-spe-full-review-20261113.md) — module, metric bổ sung và thiết kế pilot sau B1.
   [Bài học từ lượt trước](docs/analysis/exp1-spe-prior-runs-review-20261113.md) — nguồn trial hữu ích và giới hạn khi áp dụng cho suite mới.
   [A theo IP nguồn](docs/analysis/exp1-spe-a-isolation-20261113.md) — ownership, endpoint/state proof bốn nhóm và common profile.
4. [Source/config](experiments/README.md) — [Exp1 plaintext](experiments/exp1/README.md), [Exp1 mã hóa](experiments/exp1_spe/README.md); [runbook](docs/runbook.md), [setup](docs/setup.md) khi chạy.
5. [Mục lục docs](docs/README.md) — paper/fidelity/deviations, phân tích, demo, lịch sử, Kaggle và backup.
6. [Restart](docs/operation/restart.md), [backup/restore](docs/operation/backup-20261030-v2/RESTORE.md) — phạm vi snapshot và khôi phục; [session-log](docs/operation/session-log.md) chỉ đọc khi cần lịch sử.

Không đọc/tìm `archive/`, raw lịch sử hoặc cache mặc định. `CONTEXT.md` chỉ là
chỉ mục; không chứa trạng thái/kết quả. Giữ snapshot bằng chứng tại results nguyên vẹn;
phân loại hiện hành theo registry, không theo tên thư mục `official/` cũ.
