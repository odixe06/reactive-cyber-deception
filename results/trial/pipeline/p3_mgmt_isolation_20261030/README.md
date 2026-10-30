# P3 — cô lập management-plane/egress của decoy (harness netns)

Nhóm **đổi pipeline**. Code: `lab/clone_manager.py` flag `RCD_MGMT_POLICY=1`: luật iptables+ip6tables
(guest trên `mgmt0` chỉ được trả lời kết nối host mở; drop input/forward mới) và
`bridge link set dev vmXm isolated on` cho mọi tap quản trị (chặn guest↔guest, gồm cả victim).

## Lý do (rút từ đâu)

Source: manager `uvicorn 0.0.0.0:8081`, bridge `mgmt0` 10.99.0.254 dùng chung cho **victim
(10.99.0.1) và mọi clone**. Exp2/Exp3 có shell SSH trong decoy theo thiết kế honeypot, nên attacker
trong decoy có thể gọi API clone/xóa instance, hoặc SSH thẳng victim qua mgmt0 và **bỏ qua toàn bộ
redirect**.

## Harness đã chạy

`scripts/harness_mgmt_isolation_20261030.py` tự chạy trong `unshare -Urnm` (không đổi mạng host),
dùng đúng luật iptables/bridge của module. 3 lặp × 2 arm, đảo thứ tự → `harness_runs.json`.

| Probe từ clone | A hiện tại | B policy |
|---|---|---|
| API manager :8081, honeydata :8000, host :53 | 3/3 kết nối mỗi lặp | 0 |
| Victim SSH :22 / dịch vụ :11111 qua mgmt0 | kết nối | 0 |
| Mạng ngoài qua forward | kết nối | 0 |
| IPv6 link-local tới host/victim | kết nối | 0 |
| Readiness host→clone/victim (hợp lệ) | 3/3 | **3/3** |

Unauthorized connect: A 8/8, B 0/8 mỗi lặp. Probe nguồn giả mạo không có kết luận ở cả hai arm
(trùng IP victim làm hỏng ARP). Không phải KVM: chưa kiểm route/ip_forward thật trong `rcd-lab`, DHCP,
data-plane OVS của port honey; chưa đo overhead.

## KVM pilot (đã chạy, N=1)

[KVM pilot](../kvm_pilot_20261030/README.md): từ shell clone, A đọc được `/instances` và mở được SSH/dịch vụ victim qua mgmt0; B chặn hết,
readiness vẫn đạt. Container không có `nft` nên policy dùng iptables/ip6tables (harness netns đã
chạy lại với cùng luật, kết quả không đổi). Guest không có default route.
