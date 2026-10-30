# P1 — admission, reservation nguyên tử, idempotency cho clone (harness)

Nhóm **đổi pipeline**: `IDS → admission/reservation → honeydata/boot → commit → handover`.
Code: `lab/clone_manager.py` flag `RCD_CLONE_ADMISSION` (`""` gốc mặc định, `reserve`, `full`) và
`RCD_CLONE_BUDGET`; trường `op_id` trong `/clone`. Official không đổi vì flag mặc định tắt.

## Lý do (rút từ đâu)

- Đọc source: `clone()` nhả lock trước `boot()`, `instances` chỉ ghi sau khi boot xong, nên request
  đồng thời chọn cùng port/tên; `boot()` lỗi không dọn QEMU/tap/overlay.
- Thực nghiệm: Exp2 boot 3.9 s, cửa sổ race dài (official ACK); Exp1 ca **two/seq** có nhiều alert
  trong cùng khoảng; controller timeout 120 s có thể gửi lại. Mỗi VM 2048 MiB trên host ~16 GB RAM
  nên khuếch đại tài nguyên là rủi ro thật.

## Harness (đã chạy, N=3 lặp, đảo thứ tự arm)

FastAPI thật dưới uvicorn, HTTP đồng thời bằng barrier; chỉ stub tác dụng host (QEMU → tiến trình
`sleep` thật, readiness sau 1 s). **Không phải đo startup VM.**
`scripts/harness_clone_admission_20261030.py` → `harness_rows.json`.

| Kịch bản | A gốc | B reserve | C full (budget 2) |
|---|---|---|---|
| 2/8/32 req cùng op | 2/8/32 QEMU **cùng tên clone20**, orphan 1/7/31, 500 tới 8/32 | 2/8/10 VM khác port, 32→22×503, orphan 0 | **1 QEMU**, mọi req nhận cùng kết quả |
| 8 op khác | 8 QEMU, 7 orphan, 2×500 | 8 VM | peak **2**, 6×503 cấu trúc |
| Cùng op, body khác | 2 QEMU, 1 orphan | 2 VM | **409** |
| Lỗi trước spawn / sau spawn | orphan 0 / **1** | 0 / 0 | 0 / 0; retry 200 |
| Storm 16 + 2 benign | 18 QEMU, 17 orphan, benign 2/2/1 | 10 VM, benign 1/2/2 | 2 QEMU, benign **1/1/1** (budget 2 đầy) |

Invariant C đạt 3/3: spawn/op ≤1, peak ≤ budget, conflict 409, orphan 0. Tradeoff: budget nhỏ
từ chối benign thứ hai, cần chọn B theo RAM thật; không gọi "an toàn" nhờ từ chối mọi thứ.

## KVM pilot (đã chạy, N=1)

[KVM pilot](../kvm_pilot_20261030/README.md): gốc 500 + port OVS mồ côi làm request kế tiếp cũng 500; `full` 1 VM cho op trùng, dọn sạch,
request kế tiếp 200. QEMU chết vẫn chờ 180 s ở cả hai arm, nên cần fail-fast. Chưa có full Exp2.
