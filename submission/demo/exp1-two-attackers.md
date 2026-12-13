# Exp1 · Hai attacker đồng thời

Quay một lượt Full T* + H + L, ca `two/nosat`. Hai client trong Mininet
gửi tối đa 250 request TCP plaintext mỗi client đến cùng đích
`10.0.0.1:11111`. A1 dùng `10.0.0.3`, A2 dùng `10.0.0.4`. Snort
quan sát hai flow. Controller chuyển tiếp từ victim (cổng OVS 1) sang
honey (cổng OVS 2) theo từng flow. Mỗi take lưu riêng dưới `submission/demo/runs/`.

## 1. Chuẩn bị trước khi bấm quay

Từ thư mục gốc dự án, kiểm Docker và profile đang dùng.

```bash
cd /home/odixe/project/reactive-cyber-deception
systemctl is-active docker
docker ps --format 'table {{.Names}}\t{{.Status}}'
ls -d /run/rcd-*
```

Kiểm tra [bàn giao](../../docs/operation/handover.md) nếu có job đang chạy.
Chỉ khi stack đã dừng và boot hiện tại chưa có snapshot `/run/rcd-*`,
chạy từng dòng sau. Nếu Docker chỉ đang tắt và profile đã áp dụng,
chạy riêng dòng đầu. Dừng ở lệnh lỗi. Xem [runbook](../../docs/runbook.md#khôi-phục-khóa-sau-reboot).

```bash
sudo systemctl start docker
sudo bash scripts/lock_cpus.sh
sudo python3 scripts/exp1_cpu_frequency.py apply --max-mhz 3600
sudo python3 scripts/exp1_kaggle_budget.py apply
sudo python3 scripts/exp1_scheduler_partition.py apply
```

Kiểm Python và ba image đã pin. Nếu thiếu image, xem [setup](../../docs/setup.md)
và dùng đúng image ID trong [manifest](../../experiments/exp1/image_manifest.json).

```bash
PY=/home/odixe/Tools/miniconda3/envs/rcd/bin/python
"$PY" -B -c 'import dpkt, numpy, pandas, psutil, yaml'
docker image inspect --format '{{.Id}}' rcd/controller:dev rcd/lab:dev rcd/ids:dev
```

## 2. Kịch bản đọc khi quay cả bốn terminal

Mở bốn terminal ở thư mục gốc dự án và bắt đầu quay toàn màn hình.
Thực hiện phần **Thao tác** và đọc nguyên phần trích dẫn. Dán lệnh theo
thứ tự terminal 1 → terminal 2 → terminal 3 → terminal 4.

### Mở đầu · Chưa chạy lệnh

> “Đây là phần demo Experiment 1 với hai attacker chạy đồng thời trong
> Mininet. A1 có IP 10.0.0.3, A2 có IP 10.0.0.4. Hai client mở hai phiên
> TCP riêng tới cùng dịch vụ 10.0.0.1, cổng 11111. Tôi sẽ theo dõi cách
> hệ thống chuyển từng phiên từ dịch vụ thật sang honeypot.”

### Terminal 1 · Chạy lượt demo

> “Tôi bắt đầu ở terminal 1. Script Python khởi động lab và chạy đúng
> một lượt với cấu hình Full. Mỗi client dự kiến gửi 250 request, không
> có tải nền ICMP.”

**Thao tác:** Dán lệnh vào terminal 1 và nhấn Enter. Khi hiện `Take:`,
đọc câu tiếp rồi chuyển sang terminal 2.

```bash
python3 -B -m submission.demo.exp1_two run
```

> “Dòng Take cho biết nơi lưu log của lượt quay. Ba terminal còn lại
> sẽ tự mở log từ thư mục này.”

### Terminal 2 · Xem controller xử lý từng flow

> “Tiếp theo là terminal 2. Tôi mở log controller để theo dõi cảnh báo
> và chuyển giao riêng cho từng flow.”

**Thao tác:** Dán lệnh vào terminal 2, nhấn Enter và đọc tiếp.

```bash
python3 -B -m submission.demo.exp1_two events
```

> “Dòng alert cho biết flow nào được cảnh báo. Handover start là khi
> controller bắt đầu chuyển luồng. Handover done với port bằng 2 là dấu
> mốc controller ghi nhận luồng đã chuyển sang cổng nối honeypot.”

### Terminal 3 · Xem request đến backend nào

> “Ở terminal 3, tôi mở log của cả dịch vụ thật và honeypot để kiểm tra
> nơi request thực sự đến.”

**Thao tác:** Dán lệnh vào terminal 3, nhấn Enter và đọc tiếp.

```bash
python3 -B -m submission.demo.exp1_two backends
```

> “Mỗi dòng có tên backend, địa chỉ nguồn kèm cổng TCP và dữ liệu chứa
> số thứ tự request. Nhãn victim là dịch vụ thật, nhãn honey là
> honeypot. Tôi dùng hai địa chỉ 10.0.0.3 và 10.0.0.4 để đối chiếu
> từng nguồn trước và sau chuyển giao.”

### Terminal 4 · Xem reply và RTT ở phía client

> “Cuối cùng, ở terminal 4, tôi mở log phản hồi của A1 và A2.”

**Thao tác:** Dán lệnh vào terminal 4, nhấn Enter và đọc tiếp.

```bash
python3 -B -m submission.demo.exp1_two rtt
```

> “Mỗi dòng ghi số thứ tự request, thời điểm gửi, nội dung phản hồi
> và RTT. RTT là thời gian từ lúc gửi request đến lúc nhận phản hồi,
> tính bằng mili giây. Terminal có thể cập nhật theo đợt vì CSV được
> ghi có bộ đệm.”

### Khi thấy cả hai luồng chuyển giao

**Thao tác:** Giữ nguyên bốn terminal trong khung hình. Chỉ vào hai
dòng `handover_done` có cổng 2 ở terminal 2, rồi chỉ vào hai dòng
`honey` với IP tương ứng ở terminal 3. Chỉ đọc đoạn sau khi đã thấy
đủ dấu vết cho cả hai nguồn.

> “Ở terminal 2, cả A1 và A2 đều có sự kiện handover done sang cổng 2.
> Sang terminal 3, log honey có request từ cả hai địa chỉ. Như vậy
> controller đã ghi nhận chuyển giao và honeypot thực sự nhận request
> của cả hai phiên.”

Nếu thiếu dấu vết ở một flow hoặc có `handover_failed`, đọc câu này
thay cho đoạn trên và điền tên flow tương ứng:

> “Trong lượt này, tôi đã xác nhận chuyển giao của [A1 hoặc A2].
> Với [flow còn lại], log chưa đủ để xác nhận chuyển giao thành công.”

Nếu cả hai cùng thiếu dấu vết, đọc: “Trong lượt này, log chưa đủ để
xác nhận chuyển giao thành công cho cả hai phiên.”

### Kết thúc · Đọc bảng kết quả

**Thao tác:** Đợi terminal 1 in bảng. Đọc từ trái sang phải khi bốn
terminal vẫn trong khung hình. Thay phần trong ngoặc vuông bằng số
thực tế trên bảng.

> “Kết quả lượt quay: A1 nhận [số] trên 250 phản hồi hợp lệ, A2 nhận
> [số] trên 250. RTT ở phân vị 99 của A1 là [số] mili giây, của A2
> là [số] mili giây. Đây là kết quả của lượt demo hai attacker vừa chạy.”

Nếu terminal 1 dừng trước khi in bảng, đọc: “Lượt chạy dừng ở bước
[thông báo trên terminal 1], nên chưa có bảng kết quả.”

[Kết quả tổng hợp Exp1](../../docs/results.md).

## 3. Nếu take dừng

- Terminal 1 báo guard nhiệt. Mở `runtime_wait.json` trong thư mục take.
- Terminal 1 báo lượt đo chưa hoàn tất. Mở `error.txt`, `startup_error.txt`
  hoặc `lab_stdout.txt` trong đường dẫn đã in, tùy file nào có.
- Muốn dừng sớm, nhấn Ctrl+C ở terminal 1, đợi runner dọn stack rồi kiểm
  `docker ps --format '{{.Names}}'`. Nếu runner bị tắt đột ngột,
  chỉ khi xác nhận ba container thuộc take này, chạy
  `docker stop rcd-controller rcd-ids rcd-lab`.

Khi quay lại, dừng terminal 2–4 bằng Ctrl+C rồi chạy lại bốn terminal theo thứ tự trên.
