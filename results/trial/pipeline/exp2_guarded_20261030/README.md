# Exp2 hồi quy với P1+P2+P3 — 2026-10-30

Nhóm **đổi pipeline**, kiểm hồi quy: 3 cặp full Exp2 `blocking_ack` (official) so cùng mode với
`RCD_CLONE_ADMISSION=full`, `RCD_CLONE_BUDGET=2`, `RCD_ARTIFACT_GATE=1`, `RCD_MGMT_POLICY=1`; đảo thứ
tự mỗi lặp; luật iptables P3 được gỡ trước/sau mỗi lượt (assert 0 luật trước control). Image Exp2 không
LLM, 2048 MiB/1 vCPU, 125 gói. Lệnh: `PYTHONPATH=. $PY scripts/run_guarded_exp2_20261030.py`, chấm
`$PY -m rcd.netexp.analyze_exp2 --root results/trial/pipeline/exp2_guarded_20261030/<arm>`.

| N=3/arm | Control (official mode) | Guarded |
|---|---|---|
| 125 reply / alert100 / cut101 / no loss / no RST / 0 retrans / IP-MAC-TTL | 3/3 | **3/3** |
| Readiness TB (s) | 4.261 (4.253/4.279/4.252) | 4.284 (4.290/4.304/4.258) |
| overlay_s TB (s) | 0.024 | 0.052 |
| RTTmax TB (ms) | 4306 | 4330 |
| RSS peak TB (MiB) | 331.0 | 336.5 (một lượt 349.1) |

Guard không làm hỏng chức năng Exp2. Overhead nhỏ (+0.02 s readiness, chủ yếu ở bước trước boot);
N=3 không đủ quy chênh RSS. Controller không gửi `op_id` (image build sẵn; controller tự chặn alert lặp),
nên idempotency không được kích hoạt ở đây, chỉ reservation/budget/cleanup.

**Giới hạn:** không ghi lại được trạng thái iptables *trong lúc* chạy guarded; P3 đã được kiểm riêng ở
[KVM pilot](../kvm_pilot_20261030/README.md). Readiness ~4.26 s cao hơn official cũ ~3.9 s: khác phiên.

**Phát hiện:** `hd_leak=1.0` ở cả hai arm. Exp2 không LLM nên clone pillar C mang **file thật** của victim;
gate P2 chỉ kiểm file được gửi, không kiểm trường hợp "không có honeydata". Bổ sung đề xuất: clone pillar
C/I không có honeydata đã approve thì từ chối hoặc xóa `/srv/corp` (chính sách manager), có test riêng.
