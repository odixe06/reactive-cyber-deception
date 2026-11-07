# Hiệu chuẩn tải ICMP cho Exp1 — 2026-11-05

Mục đích: chọn offered load đủ gây saturation dưới ngân sách cố định, không
khớp số CPU/RAM/latency của bài. Đây là pilot cấu hình, không official20/cell.
Protocol/tiêu chí khóa trước tại [ablation protocol](../../../../docs/analysis/exp1-ablation-protocol-20261105.md).

Source TCP tác giả + adapter baseline,30 nguồn ICMP,56 byte,150 request TCP
mỗi lượt, rule separate. Quét request PPS300/600/1000/2000/3000/6000, mỗi mức
control không redirect và redirect. Chọn mức đầu control CPUmedian≥80%,
actual PPS≥90% nominal, đủ30 report và alert100; outcome redirect không được
dùng chọn. Mức chọn thử thêm2 cặp. Nếu không chọn được thì giữ nguyên kết quả,
đánh giá tiếp thay vì tự gọi một mức thấp là saturation.

Source demo không forward ICMP nên adapter bổ sung ordinary L2 PacketOut để
thực hiện các ICMP connection của bài, không cache/offload. Control chỉ ghi
alert, không chuyển endpoint. Mọi thay đổi ở adapter rõ trong source snapshot.

Artifacts: manifest/source, summary.json từng arm/run, selection.json,
CPU/events/RTT/PCAP, generator actual-rate reports và allocation/image receipt.
CPU thống kê trên thời gian client chạy; connectfailed ghi phạm vi riêng và
không thể qualify nếu không có alert100. Không coi thiếu JSON generator là
sender đạt offered rate. Trạng thái và log job: [handover](../../../../docs/operation/handover.md).

## Kết quả / khóa cấu hình

Đã audit12 run, tính lại metrics từ CSV/JSON/PCAP, source snapshot SHA256,
allocation/image và controller logs. Không exception. Scan dừng tại2000 PPS;
không chạy3000/6000 vì đã có mức qualify đầu tiên. Khóa **2000 request PPS**.

| Control rate | N | CPUmedian một core (%) | Actual request PPS | Qualify |
|---|---:|---|---|---|
| 300 | 1 | 29.96 | ~300 | Không |
| 600 | 1 | 44.89 | ~600 | Không |
| 1000 | 1 | 69.81 | ~1000 | Không |
| 2000 | 3 | 99.29 / 99.135 / 99.30 | 1999.982 / 1999.996 / 1999.997 | 3/3 |

Các control đủ30 generator reports,150 reply và alert100. Redirect cùng2000
PPS có một lượt không thấy alert dù đủ150 reply; giữ nguyên outcome, không dùng
để điều chỉnh load. verification.json là receipt; summary.json giữ mọi arm.
Đây là calibration N=1/rate, N=3 tại mức chọn, không phải kết quả20/cell.
