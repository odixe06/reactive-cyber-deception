# P1 end-to-end: controller gửi op_id + retry — Exp2 full — 2026-10-30

Nhóm **đổi pipeline** (P1). Trước đây controller không gửi `op_id` nên idempotency của manager chưa bao giờ
được kích hoạt trong Exp2 ([exp2_guarded](../exp2_guarded_20261030/README.md)). Controller cũng không retry,
nên op_id chỉ có ý nghĩa khi có retry (timeout mạng, controller khởi động lại).

## Thay đổi (sau flag, mặc định như cũ)

- `controller/rcd_controller/app.py` `request_clone`: `clone.op_id: true` gửi khóa `<client>:<port>-<server>:<port>`
  của flow; `clone.retry_timeouts_s: [...]` thử lại khi timeout/lỗi kết nối với **cùng** op_id (HTTPError không
  retry). Mặc định: một lần, timeout `timeout_s`, không op_id.
- Config trial: `exp2_blocking_ack_opid.yaml`, `exp2_blocking_ack_opid_fault.yaml` (timeout ép 1 s, 1 s, 200 s:
  hai lần đầu chắc chắn hết giờ giữa lúc boot ~4.2 s).
- Image controller build lại (`rcd/controller:dev` = `sha256:792fc8b5…`); bản trước giữ tag
  `rcd/controller:pre-opid-20261030` (`sha256:7924adea…`).

## Chạy

`PYTHONPATH=. $PY scripts/run_opid_exp2_20261030.py`; chấm `$PY -m rcd.netexp.analyze_exp2 --root <arm>`.
blocking_ack, 125 gói, 2048 MiB/1 vCPU, image Exp2 không LLM; 4 arm × 3 lặp, xoay thứ tự.

| Arm | Controller | Manager | Readiness (s) | Cut tại gói | RTTmax (ms) | Clone sống cuối lượt | Admission log |
|---|---|---|---|---|---|---|---|
| control | official | gốc | 4.237 / 4.236 / 4.222 | 101 ×3 | 4319 / 4577 / 4240 | 1 | — |
| opid | op_id | full | 4.258 / 4.234 / 4.205 | 101 ×3 | 4347 / 4462 / 4235 | 1 | reserved+committed |
| fault_orig | op_id + timeout ép | gốc (bỏ qua op_id) | — | **không redirect ×3** | 1598 / 3107 / 3106 | 1 (orphan) | — |
| fault_full | op_id + timeout ép | full | 4.211 / 4.212 / 4.204 | 101 ×3 | 4583 / 4643 / 4247 | 1 | reserved, 2× idempotent_replay, committed |

Mọi lượt: 125 reply, không mất gói, không RST, 0 server retrans, IP/MAC/TTL giữ (cả fault_orig).

## Kết quả

- **op_id không gây hồi quy**: readiness/cut/RTT như control.
- **fault_orig** (retry với manager gốc) thất bại cả 3 lượt: lần retry thứ nhất nhận **HTTP 500** sau ~0.25 s.
  Log manager: manager gốc tính port rảnh chỉ từ `instances` (clone đang boot chưa đăng ký), nên retry lấy lại tên
  `clone20`, **xóa và tạo lại overlay `clone20.qcow2` dưới QEMU đang chạy**, rồi QEMU thứ hai lỗi vì tap `vm20d`
  đã bận. Controller nhận HTTPError, `react_error`, flow **ở lại victim thật** suốt phần còn lại của phiên tấn
  công; clone20 boot xong thành orphan (overlay đã bị thay dưới nó). Đây là dạng KVM thật của hiện tượng
  "32 QEMU cùng tên" ở [harness P1](../p1_clone_admission_20261030/README.md).
- **fault_full**: hai retry gắn vào lần boot đang chạy (`idempotent_replay`), đúng 1 QEMU, cut 101, readiness
  4.21 s (không cộng thêm thời gian retry vì boot không khởi động lại).

## Giới hạn

N=3/arm, một host. Lỗi ép bằng timeout phía client; chưa thử controller khởi động lại giữa lúc boot (op_id
nằm trong RAM manager nên vẫn đúng nếu chỉ controller restart; manager restart thì mất bảng op).
