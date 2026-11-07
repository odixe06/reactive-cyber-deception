# Chẩn đoán segment 524 sau CRIU — 2026-11-06

**Trial, N=1, cấu hình B1 H2, profile Exp1 + khóa CPU.** Ghi trước khi chạy.

Giả thuyết: socket restore giữ `mss_cache` cũ tính lúc connect trong repair mode, khi clamp còn mặc định 536. CRIU nâng clamp lên
1460 sau đó nhưng kernel không tính lại, nên 536 − 12 byte timestamp = 524.

Dự đoán, 20 s sau handover:
1. `ss -tin` trong honey báo `mss:` quanh 524–536 dù `advmss` lớn hơn.
2. Đổi MTU route sang 1400 buộc tính lại: segment tại tap Attacker lên 1348 (1400 − 40 − 12), không còn 524.

Sai một trong hai thì giả thuyết không được xác nhận. Đổi MTU chỉ để kiểm cơ chế, không phải đề xuất cho B1.

```bash
bash results/trial/exp1_spe/mss_diag_20261106/run.sh
```

## Kết quả

**Cả hai dự đoán đúng.** Cùng một phiên, trước và sau khi đổi MTU route 8.6 s sau handover:

| | `ss` | Segment tại Attacker | Th |
|---|---|---|---|
| Trước handover | | 1448 | 44.7 Mbit/s (cửa sổ 5 s) |
| Sau handover | `mss:524 advmss:1460 pmtu:1500 cwnd:854` | 524 | 23.3 Mbit/s |
| Sau đổi MTU 1400 | `mss:1348 pmtu:1400 cwnd:929` | 1348 | 49.6 Mbit/s |

Xác nhận: MSS của socket restore là giá trị cũ, kernel tính lại khi MTU đường đi đổi, và đây là toàn bộ nguyên nhân mất Th trong phiên này.
Th bị giới hạn vì cwnd tính theo gói: 854 × 524 byte / 153 ms ≈ 23 Mbit/s. Điểm chưa đo trực tiếp: giá trị 536 ban đầu đến từ lúc connect trong repair mode;
chỉ khớp số học 536 − 12.

`ss` cũng báo `bytes_retrans:458500` = 875 × 524: xem [pilot F](../f_pilot_20261106/README.md).
