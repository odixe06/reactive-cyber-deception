# Exp4 · Một lượt live có tải nền

## 1. Giới thiệu trước khi chạy

**Thao tác:** Mở bốn terminal ở thư mục gốc dự án, bắt đầu quay toàn
màn hình và đọc phần này trước khi dán lệnh.

> “Experiment 4 kiểm tra controller chạy với ngân sách CPU thấp
> khi có tải nền. Tôi chạy một lượt có tải nền trên PC. Controller
> Ryu có quota 1.300 trên 10.000 micro giây, tương đương 0,13 core
> Intel, và trần RAM 4 GiB. Lab phát tải nền 40 request ICMP mỗi
> giây, đồng thời client chạy workload dự kiến 120 request TCP.
>
> Tôi sẽ kiểm ba thứ trong lượt này: controller có nhận cảnh báo
> và chuyển sang honeypot không, client nhận được bao nhiêu phản
> hồi, và CPU cùng RTT đo được là bao nhiêu.”

Đây là profile giới hạn trên PC. Mức tương đương Raspberry Pi 4
chưa được xác nhận. Log dùng tên ca `sat` cho cấu hình có tải nền.
Đọc CPU thực đo để xác định mức sử dụng quota của lượt này.
Demo kiểm nhiệt và profile, ghi CPU ngoài lab để đọc cùng kết quả.
Ngưỡng CPU ngoài lab 10% kiểm soát chất lượng campaign chính thức.

## 2. Chạy và đọc theo từng terminal

Dán lệnh vào terminal 1 trước. Đợi hiện `Take:`, rồi dán lần lượt
terminal 2 → 3 → 4. Cả ba terminal tự đọc thư mục của lần chạy đó.

### Terminal 1 · Chạy một lượt có tải nền

> “Ở terminal 1, tôi khởi động đúng một lượt có tải nền. Script kiểm
> cấu hình lab và điều kiện host trước khi bắt đầu phép đo.”

**Thao tác:** Dán lệnh, nhấn Enter rồi đợi `Take:`.

```bash
python3 -B -m submission.demo.exp4_resources run
```

> “Dòng Take cho biết thư mục đang ghi log của lượt này.”

### Terminal 2 · Theo dõi chuyển hướng

> “Ở terminal 2, tôi theo dõi log của controller khi workload đang chạy.”

**Thao tác:** Dán lệnh, nhấn Enter rồi đọc tiếp.

```bash
python3 -B -m submission.demo.exp4_resources events
```

> “Tôi tìm alert MIGRATE, rồi handover start và handover done.
> Nếu handover done ghi cổng 2, controller đã ghi nhận chuyển
> luồng sang cổng nối honeypot.”

### Terminal 3 · Theo dõi request và RTT

> “Ở terminal 3, tôi xem các dòng phản hồi và RTT do client ghi.”

**Thao tác:** Dán lệnh, nhấn Enter rồi đọc tiếp.

```bash
python3 -B -m submission.demo.exp4_resources rtt
```

> “Script chọn các request 1, 99, 100, 101, 120 nếu chúng xuất
> hiện, cùng các dòng lỗi. RTT tính bằng mili giây. Cột cuối là
> nội dung phản hồi hoặc trạng thái lỗi.”

CSV client có thể hiện theo đợt do bộ đệm.

### Terminal 4 · Hiển thị kết quả vừa đo

> “Ở terminal 4, tôi chờ bảng kết quả của đúng lượt vừa chạy.”

**Thao tác:** Dán lệnh và nhấn Enter. Giữ bốn terminal trong hình
cho đến khi bảng hiện. Điền số thực tế để đọc đoạn dưới.

```bash
python3 -B -m submission.demo.exp4_resources result
```

> “Tải nền thực đo là [số] request ICMP mỗi giây. CPU cgroup
> dùng [số] phần trăm quota. CPU ngoài lab là [số] phần trăm. Đỉnh bộ nhớ RSS của Ryu là [số]
> MiB. Client nhận [số] trên 120 phản hồi hợp lệ và ghi nhận
> [số] gói TCP reset. RTT trung bình là [số] mili giây.
> Controller [đã hoặc chưa] ghi handover sang cổng 2.”

Nếu chưa có RTT hoặc lượt dừng ở guard, đọc:

> “Phần [tên chỉ số] chưa có số đo. Terminal 1 ghi trạng thái
> [đọc thông báo thực tế của lượt chạy].”

## 3. Chuẩn bị và quay lại

- Dùng Docker và profile Exp4 đã khóa. Nếu vừa reboot, xem
  [khôi phục host Exp4](../../docs/runbook.md#exp4--baseline-pc).
- Dừng terminal 2 và 3 bằng Ctrl+C sau khi quay xong. Nếu cần take
  mới, chạy lại terminal 1 rồi mở các terminal còn lại theo thứ tự.

Nếu CPU package vượt 98°C, script dừng workload và terminal 4 hiện
lý do. Tạm dừng quay và giảm tải máy, chờ nhiệt ổn định, rồi chạy
lại từ terminal 1. Cấu hình nhập lượt yêu cầu CPU package ≤80°C
liên tục 10 giây.
