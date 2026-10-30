# Bàn giao — kết phiên 2026-10-30

Phiên theo yêu cầu user: phân tích sâu vì sao KS Table 2 chưa đạt; triển khai/kiểm P1–P3; đề xuất và chạy
pipeline mới cho Exp1/2/3 (Exp4 giữ nguyên); viết Notion khi thử nghiệm xong. Phạm vi/quyết định:
[decisions](../decisions.md) (hai dòng 2026-10-30, gồm việc **bỏ** phương án đổi nguồn điện host).

## Trạng thái khi dừng (đã kiểm)

- Git: mọi thay đổi đã commit/push (xem `git log`, đầu phiên `06f1c4f`). 117 tests PASS.
- Docker daemon bật, container `rcd-lab` đang chạy, không có VM/QEMU sống (chỉ zombie QEMU dưới PID 1 của
  container, vô hại; mất khi recreate container). Không có network campaign, analyzer hay watcher nào chạy.
- Kaggle: kernel duy nhất phiên này `nguyenminhtran060113/rcd-format-repair-eval-20261030` COMPLETE, đã pull/import
  ([ledger](kaggle-runs.md)). Không còn session GPU của dự án.
- Notion đã cập nhật: [publication 30/10](notion-publication-20261030/README.md).
- Artefact lớn ngoài Git: image trial `lab/images/victim-no-honeydata-rtcsync{,-v2}.qcow2`,
  `victim-golden-restore.qcow2`, state `lab/images/restore/{exp2-v1,exp2-v2,exp2-rtcsync-v1,exp2-rtcsync-v2,golden-wiped-v1}`
  (git-ignored, **chưa Release backup**). Dựng lại bằng `lab/vm/build_exp2_rtcsync.sh` + `lab/build_restore_state.py`.

## Kết quả phiên (đầu mối)

- [Nguyên nhân KS](../analysis/ks-root-cause-20261030.md): đa kiểm định + nền không dừng + KS đo jitter µs;
  tiêu chí song song KS-placebo 4/6, 5/6; KS-local 6/6, 5/6; primary 0/6 giữ nguyên.
- [Đề xuất + tiêu chí P1–P6](../analysis/pipeline-proposals-20261030.md), trial ở `results/trial/pipeline/`,
  `results/trial/exp3/{detectability,format_repair}_20261030`, `results/trial/exp1_tls/{ks_root_cause,stealth_monitor}_20261030`
  ([chỉ mục](../../results/trial/README.md)).
- Official **không đổi**; mọi module mới nằm sau flag mặc định tắt (`RCD_CLONE_ADMISSION`, `RCD_ARTIFACT_GATE`,
  `RCD_MGMT_POLICY`, `RCD_CLONE_RESTORE`).

## Việc tay của user

Không bắt buộc. Nếu máy khởi động lại: `sudo systemctl start docker && docker compose up -d --no-build lab`.
Nếu muốn giữ image/state trial lâu dài: cho phép backup Release mới (chưa làm).

## Việc tiếp theo đề xuất (chưa chạy; chờ user chọn)

1. P6b online: đưa monitor vào controller/IDS mirror, rollback khi vượt ngưỡng; đo độ trễ phát hiện, cost,
   false alarm trên Exp1 full. Tiêu chí: power positive control ≥ offline, false alarm ≤ 1/12.
2. P4: mgmt IP riêng cho từng clone restore (nhiều clone đồng thời); Exp2 với honeydata LLM thật qua restore;
   đo hiệu ứng TCP timestamp/uptime sau resume.
3. Controller gửi `op_id` (rebuild image controller) để kích hoạt idempotency end-to-end; Exp2 N≥3.
4. Nguyên nhân RSS +10.55% của direct+quiet (smaps), trước khi chọn tổ hợp coldboot.
5. Cân nhắc chọn official cải tiến (Exp2 async+restore, Exp3 P5) — cần user quyết định, N hiện 3/2×1000.
