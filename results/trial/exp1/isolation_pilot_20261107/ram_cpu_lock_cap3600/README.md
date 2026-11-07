# Pilot khóa CPU/RAM 3,6 GHz — 2026-11-07

**Đủ 24/24 lượt, chưa đạt tiêu chí ổn định ±1% cho mọi metric.**
Job `rcd-exp1-isolation-cap3600-20261107` kết thúc 03:11:04 UTC+7,
workflow exit0; worker `all_planned_attempts_recorded`. Đây là trial hạ tầng,
không phải baseline chính thức và không có dữ liệu nhập official.

## Thiết kế và bằng chứng

6 cặp/case × 2 case (one/two attacker, có tải ICMP) × 2 điều kiện = 24 lượt.
Cả hai phía giữ tác vụ Kaggle của user; challenge thêm proxy CPU duty25%
trên 10 CPU ngoài lab + 2 GiB RAM resident. Đo tác động proxy bổ sung trong
nền đã quan sát, không đo Kaggle bật/tắt hay lợi ích nhân quả của RAM policy.
Thứ tự/biên ±1%/bootstrap/cách đo giữ theo [protocol đã khóa](protocol.json).

- CPU2–7 cap3,6GHz; controller CPU2/2GiB, CPU3 reserved; lab CPU4–7/6GiB,
  IDS CPU4–7/1GiB. Parent min=max9GiB, swap.max0, Docker swap=RAM.
- [Audit](audit.json): 60 source SHA snapshot/active khớp, một boot;
  16 policy trước/sau đúng, images/resource/command đúng. Raw integrity,
  metrics và operational checks tính lại khớp cả24. Root CPU/IRQ/RAM snapshot
  và24 post-run snapshot giống nhau; mọi blocking check của protocol đạt.
- 0 timeout, environment guard abort, OOM, lab swap; reply coverage1,
  capture/IDS missing0, DAQ drop0. Challenge CPU thực nhận2,475–2,491 core
  trung bình mỗi lượt, RSS readiness≥2GiB, affinity readiness đúng.
- Challenge PID và3 container đã dừng; MemGuard chưa nạp.

## Kết quả paired challenge/background

Ước lượng =100×(exp(mean(log(challenge/background)))−1).
CI95% paired bootstrap10000 lần, seed20261106, N6/case.
Mỗi CI phải nằm trọn [−1%;+1%]; không bỏ lượt hay đổi tiêu chí sau khi xem.

| Case | Metric | Thay đổi | CI95% | Biên ±1% |
|---|---|---:|---:|---|
| one | RTT trung bình | -0.001% | [-0.171%; +0.150%] | Đạt |
| one | RTT p99 | +1.237% | [-0.165%; +2.882%] | Chưa đạt |
| one | Request hoàn tất/giây | +0.001% | [-0.150%; +0.171%] | Đạt |
| two | RTT trung bình | -0.131% | [-0.395%; +0.135%] | Đạt |
| two | RTT p99 | -0.305% | [-0.787%; +0.184%] | Đạt |
| two | Request hoàn tất/giây | +0.123% | [-0.131%; +0.379%] | Đạt |

[Report máy đọc](sensitivity.json): complete=true,
diagnostic_timing_within_tolerance=false, qualified=false.
RTT p99 ca one tăng điểm ước lượng1,237%, CI[−0,165%;+2,882%];
chưa xác nhận nằm trong ±1%, cũng chưa chứng minh có chậm đi >1%
với độ tin cậy95% vì CI vẫn chứa0. Không tự lặp đến khi đạt.

## Vận hành — chỉ trial, không vào kết quả chính thức

Guard98 không bị vượt theo logger; active package peak background96°C,
challenge97°C. CPU2 sampled median3,6GHz cả24, nhưng không là bằng chứng xung
thực luôn cố định. Counter thermal-state vẫn tăng: 23/24 lượt vượt bound cũ
0,1% (đã predeclare record-only trong protocol mới); challenge fraction
0,431–0,525. Đây là tỷ lệ thời gian counter báo trạng thái, không phải tỷ lệ
hiệu năng bị mất. `operational_pass=false` giữ nguyên vì check record-only này,
không có blocking failure. Không suy p99 do nhiệt từ dữ liệu quan sát này.

## Giới hạn audit / bước tiếp

RAM parent cumulative peak≈441MiB là high-watermark từ lúc tạo cgroup,
không phải peak được reset riêng mỗi lượt; chưa ép dung lượng tới9GiB.
Proxy RAM resident không phải benchmark băng thông hay kiểm chứng LLC quota.
User workload chỉ được ghi nhận ở mức tổng hợp, không xác nhận task Kaggle
liên tục hoạt động suốt24 lượt; không có phân tích nhân quả theo process.

Preflight có gọi verify_cpu_lock, nhưng cpu_lock.json bị postflight ghi đè;
không lưu riêng cpu_lock_before_workload.json. Audit đối chiếu root và24
post snapshots; không chứng minh IRQ affinity bất biến liên tục. Cần lưu
receipt trước riêng ở runner trước lô đo mới, giữ nguyên raw/source lô này.
RSS/affinity challenge chỉ kiểm tại readiness; CPU service được đo qua traffic,
không có chuỗi RSS liên tục. Không tự tuyên bố cách ly hoàn toàn hoặc3,6GHz
là cấu hình tối ưu toàn cục. Official vẫn paused, chờ quyết định profile.
