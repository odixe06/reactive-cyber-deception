# SSH đọc file: chẩn đoán performance preflight — 2026-11-13

**Functional PASS; fixed20s performance FAIL. Chưa xác định đóng góp riêng D.**
[Raw/audit](../../results/trial/exp1_spe/ssh_content_preflight_kernel43_3600_20261113/AUDITED_REPORT.md),
[suite/protocol](exp1-spe-ssh-suite-20261113.md). N1, không đổi primary/budget.

## Feedback loop đã chạy đỏ hai lần

```bash
/home/odixe/Tools/miniconda3/envs/rcd/bin/python -B -m scripts.audits.audit_exp1_spe_ssh_content --root results/trial/exp1_spe/ssh_content_preflight_kernel43_3600_20261113 --phase preflight --assert-budget
```

Replay actual PCAP/ledger, khoảng3s: audit546 checks PASS rồi exit1,
`PERFORMANCE_BUDGET_FAIL`: signed/absolute RTT và absolute throughput.
ΔRTT +64.080ms; ΔTh −2.644938%. Không có harness failure cần sửa.

## Giả thuyết trước probe

1. TS-echo chịu queueing và tỷ lệ pure ACK/data echo; median đổi theo mixture.
   Dự đoán: tách nhóm echo cho chênh lệch khác pooled median.
2. Backend sau CRIU cấp dữ liệu khác, hoặc MSS đổi kéo dài.
   Dự đoán: deficit kéo dài hoặc private MSS đổi; cần F-noD để quy riêng D.
3. Window/estimator không đủ đại diện workload download mới.
   Dự đoán: adjacent windows và application latency không đổi cùng mức với
   pooled RTT. Đây là kiểm độ nhạy, không lý do thay định nghĩa sau kết quả.

## Probe offline: giữ nguyên raw và source đo

[Helper](../../scripts/audits/diagnose_exp1_spe_ssh_content.py) đọc hai public
PCAP/ledger, lưu [JSON](../../results/trial/exp1_spe/ssh_content_preflight_kernel43_3600_20261113/performance_diagnostic.json).
Control dùng cùng cut offset8.581716s từ packet đầu. Tất cả windows dưới đây
chỉ diagnostic; primary vẫn [0,20s].

| Window so cut | Redirect wire Mbit/s | Control wire Mbit/s | Redirect pooled RTT ms | Control pooled RTT ms |
|---|---:|---:|---:|---:|
| −5…0s | 9.539850 | 9.538234 | 759.628 | 763.926 |
| 0…1s | 5.465008 | 9.538528 | 662.137 | 705.540 |
| 1…5s | 9.288644 | 9.531024 | 763.024 | 677.907 |
| 5…20s | 9.530641 | 9.530559 | 674.672 | 689.005 |
| 20…40s | 9.531059 | 9.530589 | 688.570 | 675.205 |

20s deficit5.041808Mbit; 5s đầu deficit5.043040Mbit; 5…20s gần bằng.
0…20s echo samples: redirect670 (242 pure ACK +428 data), control327
(260 pure ACK +67 data). Pure ACK median662.090 vs662.073ms, Δ≈0.017ms;
data echo765.479 vs747.758ms. Pooled median phụ thuộc mixture rõ rệt trong
trace này. Không coi pure ACK662ms là propagation RTT150ms: vẫn có queueing,
TS state và hành vi TCP; chưa có socket/queue observer đủ để định vị nguyên nhân.

Application latency theo completion trong primary: median882.415 vs882.261ms,
p99 1428.342 vs883.234ms; completed88 vs91. Phần đuôi bị ảnh hưởng dù median
gần nhau. Completion gap quanh cut chỉ chênh≈0.386ms, chưa đo toàn transient.

Private segment inventory: victim/honey/control mode1448; honey chỉ11 gói524.
Không có dấu hiệu MSS524 kéo dài như lỗi H2 cũ. Điều này không loại trừ mọi
tác động backend; PCAP tap không thay được kernel/socket observer.

Theo [RFC7323 §4.3](https://www.rfc-editor.org/rfc/rfc7323.html#section-4.3),
TSecr phản ánh TS.Recent theo quy tắc TCP, không trực tiếp là application ACK.
Suy luận từ trace: pooled TS-echo chưa đủ tách latency đường truyền khỏi trạng
thái echo/queueing trong workload này. Không kết luận estimator code sai.

## Bước tiếp đã được phép

Giữ failure, không tune depth/file/MSS/queue/window/budget. Fresh pilot12
B1/F/F+D+own controls theo protocol hiện hành để phân biệt migration/F với D,
giữ mọi outcome. Đây là phép so có noD, không lặp F+D-only để tìm pass.
Pilot vẫn screening N2; chưa official/full. Sau pilot cần báo cả primary,
application tail/completeness và diagnostic mixture; không dùng diagnostic
để thay primary hồi tố. Sau đó MQTT receiver đã audit và A old/new đã preflight
nhưng chưa qua gate; P chưa đo. [Trạng thái mới nhất](../operation/handover.md).
