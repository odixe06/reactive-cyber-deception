# Chính sách sink C/I (wipe + attestation) và P1 fail-fast — KVM 2026-10-30

Nhóm **đổi pipeline**, mở rộng P2/P1 sau khi [Exp2 guarded](../exp2_guarded_20261030/README.md) cho thấy
`hd_leak=1.0` (clone pillar C không LLM mang file thật). Code `lab/clone_manager.py`:

- `RCD_ARTIFACT_GATE=1` + pillar C/I: không có honeydata thì gắn ISO rỗng có MANIFEST, guest xóa
  `/srv/corp`. Sau readiness hash `/srv/corp` qua mgmt SSH; phải đúng tập đã approve (hoặc rỗng),
  nếu không thì hủy clone và trả 422 `attestation_failed`. Pillar A không attest (bài: availability
  không cần honeydata).
- `RCD_CLONE_ADMISSION`: readiness thoát ngay khi QEMU chết (502). `cleanup()` chờ QEMU thoát
  (SIGTERM, SIGKILL sau 5 s) và xóa instance trước khi trả lỗi.

Lệnh: `docker exec rcd-lab python3 /work/lab/pilot_pipeline_guards.py --out <dir> --parts p2b`. N=1 mỗi ca.
`run0_async_kill/`: lượt đầu, 422 trả về khi QEMU vẫn còn sống (kill bất đồng bộ); đã sửa, chạy `run1/`.

| Ca (run1) | Kết quả | File trong guest | Attest (s) |
|---|---|---|---|
| Gate tắt, pillar C, không honeydata | 200 | 5 file **thật** | — |
| Gate bật, C, golden (service honeydata chạy) | 200 | 0 (đã xóa) | 0.239 |
| Gate bật, C, image Exp2 (service bị mask) | **422**, 0 QEMU/port/overlay còn lại | 5 file thật bị phát hiện | — |
| Gate bật, C, 5 file đã approve | 200 | đúng 5 file approve | 0.277 |
| Gate bật, pillar A | 200 | 5 file thật (theo thiết kế bài) | — |
| P1 full, kill QEMU giữa readiness | **502 sau 0.224 s** (trước: 504 sau 180 s), dọn sạch | — | — |

Ca gate C nhanh hơn ~1.4 s vì có ISO thì guest không chờ 2 s tìm đĩa HONEYDATA (khớp phát hiện 2.04 s
trước đây). Hệ quả cho Exp2 không LLM: bật gate thì pillar C phải có honeydata hoặc image không mask
service, nếu không clone bị từ chối; đó là tradeoff an toàn/khả dụng, không âm thầm hạ chính sách.
