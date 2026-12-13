# Exp1 · Duy trì phiên SSH-in-TLS khi chuyển sang honeypot

## 1. Giới thiệu trước khi chạy

**Thao tác:** Mở bốn terminal tại thư mục gốc dự án và bắt đầu quay toàn
màn hình. Đọc phần dưới trước khi dán lệnh đầu tiên.

> “Ở phần này, tôi trình bày Experiment 1 với một phiên có mã hóa.
> Trong Mininet, client A1 có địa chỉ 10.0.0.3. Client tải dữ liệu thử
> qua SSH, bên ngoài bọc thêm TLS bằng stunnel. Kết nối đến địa chỉ
> dịch vụ 10.0.0.1, cổng 4433. Ban đầu dịch vụ chạy trên victim, còn
> phía honeypot sẽ tiếp nhận khi hệ thống chuyển giao.
>
> Với phiên đang mã hóa, chỉ đổi đường đi của gói tin là chưa đủ để
> phía nhận tiếp tục xử lý phiên cũ. Dịch vụ đang chạy giữ trạng thái
> của phiên trong tiến trình và socket. Ca B1 dùng CRIU để lưu trạng
> thái đó ở victim và khôi phục cây tiến trình dịch vụ cùng các socket
> ở honeypot. Client vẫn kết nối tới địa chỉ dịch vụ ban đầu.
>
> Tôi sẽ kiểm ba mục tiêu. Thứ nhất, log controller phải có cảnh báo
> cho flow, bắt đầu chuyển giao và ghi hoàn tất sang cổng nối honeypot.
> Thứ hai, log CRIU phải cho thấy thao tác lưu và khôi phục trạng thái đã
> thành công. Thứ ba, dấu vết TCP ở phía client phải còn lưu lượng
> sau mốc chuyển giao đến gần cuối lượt đo, và không thấy gói TCP reset.
>
> Tôi chạy một lượt truyền dữ liệu trong khoảng 60 giây. Lượt này
> minh họa quá trình chuyển giao và kết quả quan sát được trên một phiên.”

## 2. Chạy và thuyết minh từng terminal

Script Python có bốn chế độ. `run` mở lab và lưu bằng chứng của lượt quay.
`events`, `criu` và `session` tự đọc thư mục đó. Dán lệnh theo thứ tự
terminal 1 → terminal 2 → terminal 3 → terminal 4. Đọc đoạn thoại ngay
trước và sau từng lệnh.

### Terminal 1 · Khởi động workload SSH-in-TLS

> “Tôi bắt đầu ở terminal 1. Lệnh này khởi động lab, controller và Snort
> rồi chạy một lượt SSH-in-TLS theo cấu hình B1.”

**Thao tác:** Dán lệnh, nhấn Enter và đợi hiện `Take:`.

```bash
python3 -B -m submission.demo.exp1_encrypted run
```

> “Dòng Take cho biết thư mục bằng chứng của lượt quay. Ba terminal
> còn lại sẽ tự mở log ở đây.”

### Terminal 2 · Kiểm sự kiện controller

> “Ở terminal 2, tôi mở log để kiểm mục tiêu thứ nhất, quyết định
> chuyển giao của controller.”

**Thao tác:** Dán lệnh, nhấn Enter và đọc tiếp.

```bash
python3 -B -m submission.demo.exp1_encrypted events
```

> “Alert là lúc controller nhận cảnh báo cho flow đang chạy.
> Handover start đánh dấu lúc bắt đầu chuyển giao. Tôi sẽ tìm
> handover done với port bằng 2, tức cổng switch nối với honeypot.”

### Terminal 3 · Kiểm dump và restore của CRIU

> “Ở terminal 3, tôi mở kết quả do thành phần chạy CRIU ghi lại.”

**Thao tác:** Dán lệnh, nhấn Enter và đọc tiếp. Dòng kết quả chỉ xuất
hiện sau khi CRIU trả về.

```bash
python3 -B -m submission.demo.exp1_encrypted criu
```

> “Dump là bước lưu trạng thái cây dịch vụ tại victim. Restore là bước
> khôi phục trạng thái đó tại honeypot. Trường ok cho biết cả hai bước
> có thành công hay không. Dump s và restore s là thời gian riêng
> của từng bước, tính bằng giây.”

### Terminal 4 · Kiểm phiên ở phía client

> “Ở terminal 4, tôi mở log client và bảng tóm tắt từ bản ghi gói tin.”

**Thao tác:** Dán lệnh, nhấn Enter và đọc tiếp.

```bash
python3 -B -m submission.demo.exp1_encrypted session
```

> “Khi lượt đo kết thúc, script kiểm tra kết nối TCP phía client.
> Tôi sẽ đọc thời gian còn thấy lưu lượng sau handover và số gói reset.
> Trường session continues cho biết lưu lượng có kéo dài đến gần hết
> thời gian chạy và không có reset theo dấu vết ghi được hay không.”

Client tải dữ liệu thử nên `client.log` có thể trống. Bảng có sau khi
runner đọc PCAP. `client_exit: 124` có thể do giới hạn thời gian 60 giây.

## 3. Kết thúc · Đối chiếu ba mục tiêu

**Thao tác:** Giữ cả bốn terminal trong khung hình. Chỉ vào
`handover_done` tại terminal 2, `"ok": true` tại terminal 3 và bảng
ở terminal 4. Nếu cả ba mục tiêu đạt, điền số thực tế rồi đọc:

> “Controller đã ghi nhận chuyển giao sang cổng 2. CRIU báo dump và
> restore thành công. Sau mốc chuyển giao, bản ghi phía client còn lưu
> lượng khoảng [số] giây và ghi nhận 0 gói TCP reset. Đây là dấu vết
> cho thấy kết nối dùng cho phiên truyền dữ liệu tiếp tục đến gần cuối
> lượt demo.”

Nếu một trong ba mục tiêu chưa đạt, đọc:

> “Trong lượt này, tôi đã quan sát được [dấu vết có trên màn hình].
> Mục tiêu [cảnh báo và chuyển giao / dump và restore / phiên tiếp tục]
> chưa có đủ dấu vết để xác nhận.”

## 4. Chuẩn bị và quay lại

- Dùng Docker và profile Exp1 đã thiết lập ở clip plaintext. Nếu máy
  vừa reboot, xem [khôi phục profile](../../docs/runbook.md#khôi-phục-khóa-sau-reboot).
- Chờ lượt plaintext cũ kết thúc và stack dừng trước khi chạy terminal 1.
- Nếu terminal 1 báo lỗi, xem thư mục `Take:` và các file
  `error.txt`, `lab_stdout.txt`, `criu_dump.log` hoặc `criu_restore.log`
  nếu có.
- Khi quay lại, dừng các lệnh xem log ở terminal 2–4 bằng Ctrl+C rồi
  chạy lại từ terminal 1. Mỗi lượt có thư mục riêng dưới `submission/demo/runs/`.

[Phạm vi và kết quả tổng hợp Exp1 SPE](../../experiments/exp1_spe/README.md).
