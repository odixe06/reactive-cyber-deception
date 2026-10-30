# P4 — clone bằng restore snapshot (pilot) — 2026-10-30

Nhóm **đổi pipeline / nhánh kiến trúc riêng** (phương án (c) "suspended machine" bài có cân nhắc,
không phải coldboot (b) bài chọn). Code: `lab/clone_manager.py` flag `RCD_CLONE_RESTORE=<dir>` (chỉ
clone, không áp victim; từ chối 409 nếu kèm ISO honeydata). `lab/build_restore_state.py` boot một
clone qua chính `boot()` (2048 MiB/1 vCPU, image Exp2 không LLM), chờ 10 s, live-migrate RAM ra
`state.bin`, giữ overlay làm `disk.qcow2`. State ở `lab/images/restore/` (git-ignored, ~290 MB).

## Lý do (rút từ đâu)

Blocking official RTTmax ~3.93 s; async 2026-10-26 latency phẳng nhưng cut 122–128; quiet/direct
chỉ −24–34% readiness, sàn coldboot ~3 s. Readiness <1 s là điều kiện để async cut gần 101.

## Pilot (N=3 mỗi arm, xen kẽ; `lab/pilot_pipeline_guards.py --parts p4`)

- `pilot/` (state `exp2-v1`): restore **0/3** (504). Nguyên nhân đã xác nhận qua QMP: builder gọi
  `stop` trước `migrate`, runstate paused đi theo stream nên clone tiếp tục ở trạng thái paused.
- `pilot_v2/` (state `exp2-v2`, live migrate, không stop):

| Arm | Readiness (s) | RSS lúc ready (MiB) | Dịch vụ | Lệch đồng hồ guest (s) |
|---|---|---|---|---|
| Coldboot | 4.245 / 4.255 / 3.287 | 332.2 / 333.0 / 314.8 | active | −1.04 / −0.96 / −0.86 |
| Restore | **0.248 / 0.253 / 0.224** | 327.1 / 326.9 / 327.0 | active | **−11.0 / −14.0 / −29.8** |

Restore nhanh ~17× nhưng **đồng hồ guest lùi đúng bằng tuổi snapshot**: lộ dấu (attacker chạy `date`,
log, TLS/cert time). Mọi clone restore còn dùng chung mgmt MAC/IP (10.99.0.99), nên chỉ 1 clone một
lúc; machine-id giống nhau ở cả hai arm (cùng golden), không phải rủi ro riêng P4.

## Chưa làm

Bước chỉnh đồng hồ sau restore (đo thêm latency), rồi Exp2 full `async`+restore so `blocking_ack`
official và async coldboot, N=3: readiness, |cut−101|, RTTmax, noRST/retrans, RSS, lệch đồng hồ.
