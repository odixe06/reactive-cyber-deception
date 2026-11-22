# Exp2 KVM — kết quả official hoàn tất

**280 lượt hợp lệ, 20 khối và N=20/arm.** Mỗi khối có 12 arm và hai đối chứng.
Khối 1–18 chạy kernel `7.0.0-43-generic`, khối 19–20 chạy
`7.0.0-44-generic` theo quyết định ngày 22/11/2026. Baseline ghép
`baseline_control`; mọi arm rebuild ghép `rebuild_control` cùng khối, boot và root.

## Kết quả gộp

| Arm | Pause (ms), mean ± SD | Redirect | Không mất phản hồi | Không server retrans | Xử lý đúng 1 lần |
|---|---:|---:|---:|---:|---:|
| `baseline` | 4422.58 ± 23.71 | 20/20 | 20/20 | 0/20 | 0/20 |
| `prepare_70` | 3.16 ± 1.09 | 20/20 | 20/20 | 20/20 | 20/20 |
| `blocking_full` | 4105.21 ± 20.94 | 20/20 | 20/20 | 20/20 | 20/20 |
| `direct_boot` | 3125.83 ± 226.65 | 20/20 | 20/20 | 20/20 | 20/20 |
| `prepare_70_without_ack` | 3.74 ± 1.68 | 20/20 | 20/20 | 20/20 | 20/20 |
| `prepare_70_without_clock` | 3.71 ± 0.91 | 20/20 | 20/20 | 20/20 | 20/20 |
| `prepare_70_without_transport` | 2.92 ± 0.85 | 20/20 | 20/20 | 20/20 | 20/20 |
| `prepare_70_without_handover` | 2.98 ± 1.24 | 20/20 | 20/20 | 0/20 | 0/20 |
| `without_ack` | 4098.24 ± 25.04 | 20/20 | 20/20 | 0/20 | 20/20 |
| `without_clock` | 4099.34 ± 22.97 | 20/20 | 20/20 | 20/20 | 20/20 |
| `without_transport` | 4099.82 ± 20.86 | 20/20 | 20/20 | 20/20 | 20/20 |
| `without_handover` | 5823.62 ± 20.77 | 20/20 | 20/20 | 0/20 | 0/20 |
| `baseline_control` | 1.52 ± 0.90 | 0/20 | 20/20 | 20/20 | 20/20 |
| `rebuild_control` | 2.18 ± 4.44 | 0/20 | 20/20 | 20/20 | 20/20 |

Pause là RTT lớn nhất sau alert trừ RTT tham chiếu trước alert. Số pass chia
cho số lượt có giá trị theo tiêu chí. Toàn bộ kết quả và độ lệch chuẩn mẫu ở
[aggregate.csv](aggregate.csv). Hai đối chứng giữ phiên trên Victim theo thiết kế.

Full `prepare_70` có pause **3.16 ± 1.09 ms**
so với **4422.58 ± 23.71 ms** ở baseline.
Full xử lý đúng một lần 20/20, không mất phản hồi
20/20 và không có server retrans 20/20.
Tiêu chí header, IP/MAC, hop, kích thước gói và RST nằm trong bảng aggregate.

Trong workload 125 request, PREPARE tại gói 70 cho clone thời gian boot trước
alert. Pause của `blocking_full` vẫn là 4105,21 ± 20,94 ms. KPI#2 trung bình
của hai nhánh xấp xỉ 4,24 giây. Direct boot giảm KPI#2 xuống 3,26 giây.

- Bỏ Handover khiến cả hai chế độ có server retrans và xử lý trùng ở 20/20 lượt.
- Bỏ ACK splitting khi chờ clone khiến 20/20 lượt có server retrans. Ở chế độ
  clone đã sẵn sàng, cả full và nhánh bỏ ACK splitting đạt 20/20 trên tiêu chí này.
- Bỏ Transport khiến cả hai chế độ đạt 0/20 trên tiêu chí giữ dạng header và
  kích thước gói.
- Bỏ Clock khi chờ clone cho bước nhảy TCP timestamp trung bình −4253,97 ms,
  so với −2,24 ms ở `blocking_full`. Các nhánh thiếu TCP timestamp có giá
  trị clock không xác định. [Bảng metric](aggregate.csv).

## Theo boot và kernel

| Kernel | N full | Pause full (ms), mean ± SD |
|---|---:|---:|
| `7.0.0-43-generic` | 18 | 3.20 ± 1.10 |
| `7.0.0-44-generic` | 2 | 2.83 ± 1.35 |

Kernel đổi cùng thời điểm và nhóm khối. Khác biệt theo kernel là mô tả,
kernel 44 chỉ có N=2/arm. Dùng bảng kernel 43 như đối chiếu độ nhạy cho số gộp.
[Theo boot](by_boot.csv), [theo kernel](by_kernel.csv), [sai khác ghép khối](paired_differences.csv).

## Audit và provenance

- 252 lượt prefix khớp 9.360 SHA. 28 lượt khối 19–20 đủ controls, guard, PCAP
  và log, ghi 1.040 SHA raw. Tái tính 280 dòng metric khớp nguồn. [Audit](audit.json).
- Khối 20 attempt 1 loại 5 lượt vì `baseline_control/r20` có housekeeping
  14,10%. Từ receipt loại đến invocation kế mất 205.03 giây.
  Tổng 102 lượt loại vận hành và 12 lượt khối dở ngoài N.
  Method outcomes giữ trong N. [Receipt loại](../../../trial/exp2/runtime_exclusions/full_ablation_resume28_kernel44_3600_20261122/block20_attempt01/exclusion.json).
- Cap 5 và cooldown 180 giây áp cho đoạn cuối. Hai lượt đầu khối 19 đã lưu
  trước khi đổi cap, giữ cùng boot và profile. [Receipt đổi cap](../full_ablation_resume28_kernel44_3600_20261122/operations/attempt_limit_5/policy.json).
- [Selection](selection.json) ghi đường dẫn raw, control, boot và kernel theo
  lượt. [Bảng lượt](runs_with_boot.csv) ghi metric và provenance.
