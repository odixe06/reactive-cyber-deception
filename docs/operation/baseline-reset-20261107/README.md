# Reset baseline kernel42 — 2026-11-07

User cho xóa **chỉ raw campaign hiện tại**, gọn context/docs và push GitHub trước
chạy lại baseline. Đã xóa `baseline/` và `controls/` trong
`results/official/exp1/paper_baseline_3600_20261107`: **10.765 file,55.345.287 byte**.
Không xóa trial/validation, campaign khác, manifest/source/log/receipts.

Trước xóa:193finalized,13completeblocks=182balanced,11finalized thuộcpartialblock14,
1pendingrun. Đây không phải cohort280 hoàn tất. Sau reset officialN mới=0;
không resume/import lại182 vào kernel43.

- [Receipt](receipt.json): scope, thời điểm, SHA inventory và kiểm giữprovenance.
- [Inventory](deleted_file_inventory.json): đường dẫn/size/SHA256 từngfile đãxóa.
- [Metrics193](retained_run_metrics.csv): tái tính từ raw+integrity trước xóa, referenceonly;
  cờcomplete_matched_block phân biệt182balanced và11partial, không báo là kết quả mới.
- [Manifest](manifest.json), [pauseaudit](owner_pause_audit.json): provenance trước xóa.
- Source57SHA, log và receipt khác giữ tại [root cũ](../../../results/official/exp1/paper_baseline_3600_20261107/README.md).

Không thể recompute packetlevel từ raw đãxóa; không suy zeroerrortừfilekhôngcòn.
Kernel42→43 do updateUbuntu15:26 ngày2026-11-07, có hiệu lực sau reboot.
[Quyếtđịnh](../../decisions.md), [việc tiếp](../handover.md).

[Checks](checks.json):268tests/24Composeconfigs/currentcontextlinksPASS;secretpatternscan0match. Khôngtraffic/newbaseline.
