# Pilot baseline theo bài + code tác giả — 2026-11-05

Không phải cohort chính thức20/cell. Thiết kế và danh sách thích nghi tối thiểu:
[baseline reconstruction](../../../../docs/analysis/exp1-baseline-reconstruction-20261105.md).
Hai file TCP source tác giả được import trực tiếp, nguyên SHA256; lớp bao xử lý
scope theo flow, cổng attacker và policy repeat. Không dùng Flow/Translator của
rebuild. Cùng ngân sách controller CPU2/2GiB, lab CPU4–7/6GiB, IDS CPU4–7/1GiB.

## Startup

`startup/one_nosat_r1`: một lượt thử. Đủ250 reply, một handover tại request100,
không mất reply, không RST thấy ở attacker. RTTmean156.25ms, handover4.739ms;
chỉ là N=1, không suy kết quả trung bình phương pháp từ đây. Analyzer báo
header thay đổi và3 lần lặp seq server; cần phân biệt retrans/replay ở PCAP
trước khi gọi là lỗi mất dữ liệu. RTT deviation vùng attack4.211ms, control
window3.628ms theo quy ước analyzer hiện có. Không sửa baseline để ép ≤3ms.

Source author replay request100: cả victim/honey đều log `sent=100`; đây là
hành vi replay đã công bố, chưa đồng nghĩa ứng dụng client nhận reply trùng.
Request101 trở đi xuất hiện trên honey. Manifest chưa được thêm ở lượt startup;
pilot ba ca tiếp theo có frozen source/image manifest và allocation từng run.

## Pilot ba ca

`three_cases/`: one/two/seq, mỗi ca250 request/client, không tải ICMP, N=1/ca.
Rule separate đã chọn; client gửi kế ngay khi nhận reply, server không sleep.
Lưu logs controller, PCAP, server log, events/samples, source snapshot, allocation,
rounds/aggregate/fig4 từ analyzer. Job completion chỉ chứng minh runner/analyzer
xong; phải kiểm kết quả từng flow/handover trước chọn cấu hình.

Đã kiểm xong: source snapshot SHA khớp; không exception controller; allocation
đúng. Mọi flow đủ250 reply đúng shape, noRST, đúng số lần handover; seq ports2→1.
Payload ở backend được nối theo stream để loại ảnh hưởng split/coalesced recv:

| Ca | Số flow | Request backend thiếu | Replay cả hai endpoint | Header đổi | Window post/pre |
|---|---:|---|---|---|---:|
| one | 1 | 0 | request100 | Có | 128× |
| two | 2 | 0 mỗi flow | request100 mỗi flow | Có | 128× mỗi flow |
| seq | 1 | 203,232 | request100,200 | Có | 128× |

PCAP attacker có đủ requestID, backend stream không có byte ngoài format.
Chưa quy nguyên nhân thiếu203/232 cho module cụ thể; đây là observation N=1,
không tự sửa transport baseline. Đủ reply đơn thuần không chứng minh app đúng.
`integrity.json` lưu từng flow, `run_metrics.csv` và `aggregate_by_run.csv` dùng
đúng N=1/case; `aggregate.csv` legacy đếm rows attacker nên two hiện rounds=2,
không được dùng cột đó để nói có2 lượt độc lập.

Adapter tiếp theo bổ sung ordinary ICMP L2 forwarding và react:false control
cho load calibration (source demo thiếu ICMP); không thay thân TCP migration.
`three_cases/source/` giữ bản adapter lúc đo, không trộn snapshot mới vào pilot.

Trạng thái/job/log hiện tại ở [handover](../../../../docs/operation/handover.md).
