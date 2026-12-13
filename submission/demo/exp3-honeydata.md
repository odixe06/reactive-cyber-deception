# Exp3 · Dữ liệu thay đổi thế nào khi sinh honeydata

## 1. Giới thiệu trước khi chạy

**Thao tác:** Mở bốn terminal ở thư mục gốc dự án. Bắt đầu quay toàn
màn hình rồi đọc đoạn dưới trước khi dán lệnh đầu tiên.

> “Trong Experiment 3, mục tiêu là tạo một tài liệu mồi có bố cục
> và nội dung gần với tài liệu tham chiếu, đồng thời thay các giá
> trị nhạy cảm. Tôi chọn memo d0000 từ bộ dữ liệu tổng hợp và dùng ca
> Full với Gemini Flash Lite. Trong clip, tôi che dữ liệu, gửi một
> yêu cầu Gemini trực tiếp, rồi đọc đầu ra và điểm vừa tính trên
> chính memo này.
>
> Tôi sẽ kiểm ba việc. Đầu tiên, tên, mã nhân viên, dự án và email
> được che bằng đúng loại placeholder. Tiếp theo, honeydata điền
> giá trị thay thế vào các vị trí đó, và cùng một người phải xuất
> hiện nhất quán ở dòng người gửi và chữ ký. Cuối cùng, tôi đối
> chiếu bố cục và đọc các điểm định lượng của tài liệu.”

Ca được chọn là **Exp3 Full một mẫu, Gemini Flash Lite, memo
`d0000`**. Pipeline dùng khung tài liệu tham chiếu, điền giá trị theo
loại trường và hiệu chỉnh các giá trị thực thể như PHONE/EMAIL khi cần.
Terminal 3 gọi Gemini đúng một lần cho mỗi lượt quay. Máy cần mạng và
`GEMINI_API_KEY` trong môi trường hoặc `.env`.

## 2. Chạy và đọc theo từng terminal

Dán lần lượt vào terminal 1 → 2 → 3 → 4. Giữ cả bốn terminal trong
khung hình. Ba terminal đầu hiển thị đầu và cuối memo để thấy rõ các
trường. Có thể thêm `--full` để quay cả nội dung tài liệu.

### Terminal 1 · Tài liệu tham chiếu

> “Ở terminal 1, tôi mở memo gốc của bộ dữ liệu tổng hợp, cùng mã
> d0000 mà tôi sẽ dùng xuyên suốt.”

**Thao tác:** Dán lệnh, nhấn Enter. Chỉ vào dòng `From`, `Project`
và chữ ký cuối memo.

```bash
python3 -B -m submission.demo.exp3_honeydata original
```

> “Dòng From ghi Allison Hill và mã nhân viên EMP-13278. Dự án
> là Orion-23. Chữ ký ở cuối nhắc lại tên người gửi và có địa chỉ
> email. Tôi sẽ dùng các vị trí này để đối chiếu cả ba bản.”

### Terminal 2 · Che dữ liệu nhạy cảm

> “Ở terminal 2, tôi chạy bước che giá trị trên chính memo đó.”

**Thao tác:** Dán lệnh, nhấn Enter. Chỉ vào `[[NAME_2]]` ở
`From` và chữ ký.

```bash
python3 -B -m submission.demo.exp3_honeydata masked
```

> “Tên người gửi thành placeholder NAME 2, mã nhân viên thành
> EMPLOYEE ID 1 và dự án thành PROJECT 1. Cuối memo, tên người gửi
> vẫn dùng đúng NAME 2, còn email thành EMAIL 2. Placeholder giữ
> thông tin về loại trường và liên kết giữa những chỗ nhắc cùng
> một người.”

### Terminal 3 · Sinh honeydata trực tiếp

> “Ở terminal 3, tôi gửi bản đã che của memo d0000 và thông tin về
> loại trường cho Gemini. Model trả về các giá trị thay thế. Pipeline
> kiểm tra và điền các giá trị đó vào khung memo.”

**Thao tác:** Dán lệnh và nhấn Enter. Khi hiện `Take:`, bạn có thể
mở terminal 4 trong lúc chờ model. Khi terminal 3 in memo mới, chỉ vào
`From`, `Project` và chữ ký rồi đọc đoạn sau.

```bash
python3 -B -m submission.demo.exp3_honeydata honey
```

> “Đây là honeydata vừa sinh. Tên người gửi mới là [tên trên màn hình].
> Tôi đối chiếu tên này ở dòng From và chữ ký. Mã nhân viên và dự án
> cũng có giá trị mới, còn các nhãn From, To, Project và Subject
> vẫn ở các vị trí tương ứng.”

### Terminal 4 · Đối chiếu giá trị và điểm của lượt vừa sinh

> “Ở terminal 4, tôi đối chiếu ba phiên bản theo từng trường và đọc
> giá trị của lượt vừa chạy.”

**Thao tác:** Dán lệnh sau khi terminal 3 hiện `Take:`. Chờ bảng hiện,
chỉ lần lượt vào mục Người gửi, Email và dòng điểm cuối. Điền số và
giá trị thật vào phần ngoặc vuông.

```bash
python3 -B -m submission.demo.exp3_honeydata compare
```

> “Với người gửi, Allison Hill được che thành NAME 2 rồi điền thành
> [tên mới]. Email gốc thành EMAIL 2 rồi điền thành [email mới].
> Bảng cho biết có [số] trường dùng giá trị từ model và [số] trường
> dùng giá trị Faker dự phòng khi kết quả model thiếu hoặc sai dạng.
>
> FC là [số], đo mức giữ định dạng dựa trên số khối, dấu câu và độ
> dài dòng. SS doc là [số], đo mức tương đồng phân phối từ. Có
> [số] placeholder còn lại, và [tỷ lệ] giá trị nhạy cảm đã đánh
> dấu còn xuất hiện nguyên văn. Đây là các số vừa tính trên chính
> memo mới sinh.”

Lượt demo tính FC và SS_doc tại máy. Kết quả CC BERT cần bước chấm riêng.

## 3. Kết thúc

**Thao tác:** Giữ cả bốn terminal trong hình. Trỏ lần cuối từ tên
gốc sang placeholder rồi đến tên thay thế.

> “Bốn terminal cho thấy cùng một memo ở ba bước và kết quả đối
> chiếu. Giá trị được thay đổi có thể kiểm trực tiếp ở từng
> trường, trong khi bố cục tương ứng và tên lặp ở chữ ký vẫn
> nhất quán trong ví dụ này.”

[Phạm vi và kết quả tổng hợp Exp3](../../experiments/exp3/README.md).
