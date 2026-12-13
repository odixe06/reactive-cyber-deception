# Exp2 · PREPARE và handover integrity

## 1. Giới thiệu trước khi chạy

**Thao tác:** Mở bốn terminal tại thư mục gốc dự án, quay cả màn hình,
rồi đọc phần dưới trước khi dán bất kỳ lệnh nào.

> “Trong Experiment 2, một client Mininet gửi 125 request TCP thử nghiệm
> đến dịch vụ của máy ảo victim. Khi hệ thống nhận cảnh báo, mục tiêu là
> chuyển luồng sang honeypot KVM được tạo theo yêu cầu, đồng thời giữ
> request và phản hồi của phiên đang chạy.
>
> Tôi chọn ca Full có tên prepare 70. Snort dùng hai ngưỡng trên lưu
> lượng TCP phù hợp với rule. PREPARE ở ngưỡng 70 để bắt đầu khởi động
> clone và MIGRATE ở ngưỡng 100 để kích hoạt chuyển giao. Clone có 1
> vCPU và 2 GiB RAM. Cấu hình bật handover integrity, tức controller
> ưu tiên chuyển ở thời điểm bên client đã xác nhận dữ liệu đang chờ,
> và giữ payload đến trong lúc chuyển để chuyển tiếp khi backend mới
> sẵn sàng.
>
> Tôi sẽ kiểm ba mục tiêu. Thứ nhất, clone đã sẵn sàng trước hay sau
> cảnh báo MIGRATE và controller có chuyển sang cổng 2 hay không.
> Thứ hai, log hai backend có cho thấy mỗi ID request được xử lý đúng
> một lần, và victim có còn xử lý request sau mốc cảnh báo hay không.
> Thứ ba, tôi kiểm số phản hồi hợp lệ, TCP reset và độ tăng RTT mà
> client quan sát quanh lúc chuyển giao.”

Ngưỡng rule đếm gói TCP PSH/ACK. Request ID do ứng dụng ghi riêng.
Đọc giá trị ID thực tế từ log và kết quả của lượt quay.

## 2. Chạy và đọc theo từng terminal

Dán lệnh theo thứ tự terminal 1 → 2 → 3 → 4. Script Python tự tìm
thư mục lượt quay. Giữ cả bốn terminal trong khung hình.

### Terminal 1 · Chạy ca Full prepare_70

> “Tôi bắt đầu ở terminal 1. Lệnh này chạy ca prepare 70 bằng runner
> thử nghiệm của dự án. Runner cũng chạy kèm một lượt đối chứng, còn
> các terminal bên cạnh sẽ theo dõi riêng ca prepare 70.”

**Thao tác:** Dán lệnh, nhấn Enter, đợi dòng `Take:` rồi chuyển sang
terminal 2.

```bash
python3 -B -m submission.demo.exp2_prepare run
```

> “Take là thư mục log. Runner sẽ kiểm môi trường rồi khởi động lab.
> Tôi chuyển sang terminal 2 để theo dõi chuỗi sự kiện.”

Runner có thể chạy đối chứng trước. Log `EXP2_RUN` cho biết lượt hiện tại.
Có thể cắt đoạn chờ môi trường và khởi động VM khi dựng video.

### Terminal 2 · Theo dõi PREPARE, clone KVM và handover

> “Ở terminal 2, tôi xem thời điểm gửi cảnh báo, tạo clone và
> chuyển luồng. Đây là bằng chứng cho mục tiêu thứ nhất.”

**Thao tác:** Dán lệnh, nhấn Enter rồi đọc tiếp.

```bash
python3 -B -m submission.demo.exp2_prepare events
```

> “PREPARE yêu cầu tạo clone sớm. Tôi tìm clone requested, rồi
> clone ready. Tôi đối chiếu clone ready với alert MIGRATE để biết
> máy ảo đã sẵn sàng vào thời điểm chuyển hay chưa. Sau MIGRATE,
> handover start đánh dấu lúc bắt đầu chuyển, còn handover done
> với port bằng 2 ghi nhận chuyển sang cổng nối clone.”

Nếu có `pending`, đây là số mục đang chờ khi bắt đầu chuyển giao.
`replayed` trong `handover_done` tính theo byte tại bước đó.
Dùng log ứng dụng ở terminal 3 để kiểm ID request.

### Terminal 3 · Kiểm handover integrity bằng log ứng dụng

> “Ở terminal 3, tôi mở kết quả đối chiếu request ID do hai backend
> ghi nhận. Kết quả xuất hiện sau khi runner thu log từ hai máy ảo.”

**Thao tác:** Dán lệnh, nhấn Enter rồi đọc tiếp.

```bash
python3 -B -m submission.demo.exp2_prepare integrity
```

> “Dòng đầu xác nhận ca prepare 70 bật handover integrity. Bảng cho
> biết request đầu tiên clone nhận, số request sau mốc MIGRATE mà
> victim còn xử lý, số ID thiếu và số ID bị xử lý lặp. Tôi chỉ xác
> nhận xử lý đúng một lần khi số ID thiếu và số ID lặp đều bằng 0.”

### Terminal 4 · Kiểm phản hồi, thời gian và RTT ở phía client

> “Ở terminal 4, tôi xem số phản hồi hợp lệ và các mốc thời gian
> để kiểm trải nghiệm của client trong lúc chuyển giao.”

**Thao tác:** Dán lệnh, nhấn Enter rồi đọc tiếp.

```bash
python3 -B -m submission.demo.exp2_prepare client
```

> “Cột clone sẵn sàng so với MIGRATE cho biết clone đi trước hay
> đến sau cảnh báo. Giá trị âm nghĩa là clone đã sẵn sàng trước.
> Thời gian MIGRATE đến handover done là thời gian từ cảnh báo
> đến lúc chuyển xong. Bảng cũng ghi số reply hợp lệ trên 125,
> số TCP reset và phần RTT tăng cao nhất kể từ cảnh báo. Phần
> RTT tăng được tính bằng RTT cao nhất từ mốc MIGRATE trừ RTT
> trung vị của request 50 đến 94.”

## 3. Kết quả · Đọc số thực tế trên màn hình

**Thao tác:** Khi terminal 3 và 4 có số, giữ cả bốn terminal trong
khung hình. Đọc theo ba đoạn, điền giá trị thật ở vị trí ngoặc vuông.

> “Về PREPARE, clone sẵn sàng [số giây] [trước hoặc sau] MIGRATE.
> Controller [đã hoặc chưa] ghi handover done sang cổng 2.”
>
> “Về handover integrity, request đầu tiên tại clone là [ID]. Log
> hai backend ghi nhận [số] ID thiếu và [số] ID bị xử lý lặp.
> Victim còn xử lý [số] request có ID sau mốc MIGRATE.”
>
> “Về phía client, lượt này nhận [số] trên 125 reply hợp lệ và
> ghi nhận [số] TCP reset. RTT tham chiếu là [số] mili giây.
> RTT cao nhất kể từ MIGRATE là [số] mili giây, chênh [số]
> mili giây so với tham chiếu.”

Nếu cả số ID thiếu và lặp bằng 0, đọc thêm:

> “Trong lượt này, log ứng dụng ghi nhận mỗi request được xử lý
> đúng một lần trên hai backend.”

Nếu có mục ghi `chưa đo được` hoặc chuyển giao thất bại, đọc:

> “Lượt này ghi nhận [dấu vết đã có]. Phần [tên mục] chưa đủ
> dữ liệu để xác nhận.”

Kết quả lượt quay dùng để minh họa. [Kết quả tổng hợp Exp2](../../docs/results.md#exp2-official--280-lượt-hoàn-tất-audit-n20arm).

## 4. Chuẩn bị và quay lại

- Dùng Docker, profile Exp2, KVM, golden image và khóa SSH lab.
  Nếu vừa reboot hoặc runner báo lỗi profile, làm bước khóa host
  trong [runbook Exp2](../../docs/runbook.md#exp2).
- Nếu script báo stack đang chạy, đợi lượt trước kết thúc. Nếu cần
  quay lại, dừng trình xem log ở terminal 2–4 rồi chạy lại terminal 1.
- Nếu runner báo lỗi, xem terminal 1 và file `error.txt`,
  `startup_error.txt`, `lab_stdout.txt` hoặc `clone_manager.log`
  trong thư mục `Take:` nếu có.
