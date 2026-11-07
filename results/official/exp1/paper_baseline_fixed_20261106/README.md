# Baseline Exp1 mới — cấu hình cố định, 2026-11-06

Chạy mới20block×14=280lượt:120baseline (6case×20),120matchedcontrols,
20seq/nosat echo-ID và20probecontrols. Không nhập lượt từ trial/cohort cũ.

Author TCPcore nguyên gốc +paper reconstruction adapter;250original-payload
request/attacker,nextrequest ngay sau reply;rule SID riêng/count100/60s;
30ICMPsources/2000requestPPS/56B. WARNING30 chung. ControllerCPU2/2GiB,
CPU3reserved;labCPU4–7/6GiB,IDSCPU4–7/1GiB;orchestration8–15.
TrầnCPUlab4GHz;fullhostpolicy/config/images/source freeze trongmanifest/source.
Mọi nhánh/control dùng cùng policy và công thức metric gốc+bổ sung.

`control_map.json` ghép từng cặp;`run_metrics.csv`/`aggregate_by_run.csv` tạo
khi đủ campaign. Kết quả xấu của baseline vẫn là outcome;không thiếu redirect
thành stealthsuccess hoặc loại reply-ID/backend faults. Timeout có đủ dữ liệu
vẫn giữ outcome;missingartifact dừng để audit. Không chọn chỉ lượt thành công.

Workflowmarker có thể là hoàn tất hoặc tạm dừng có checkpoint;đọc
`campaign_receipt.json`,manifest vàraw để xác nhận N. Tiến độ tại
[docs/results.md](../../../../docs/results.md),nguồntrạngthái tại
[registry](../../../classification.json). Khởi chạy từN0,không coi trial14 làN mới.
