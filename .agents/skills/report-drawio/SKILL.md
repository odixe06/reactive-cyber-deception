---
name: report-drawio
description: Vẽ hình kiến trúc, sequence, pipeline và topo mạng của báo cáo bằng draw.io, xuất PNG. Use when a report needs a system diagram or an experiment topology drawn to match the rebuild.
---

# Hình draw.io cho báo cáo

## Quy trình

1. **Lấy topo thật**: đọc code lab của experiment (`lab/exp*.py`: `addHost`, `addLink`, `port2=`, flow cài sẵn) để có đúng host, switch, cổng và luồng. Hình phải khớp bản dựng lại, không khớp bài gốc. Xong khi mỗi node và mỗi link trong hình có dòng code tương ứng.
2. **Viết generator**: một file Python, mỗi hình một hàm, dùng helper [`scripts/dio.py`](scripts/dio.py) (tọa độ tuyệt đối). Mẫu đầy đủ 7 hình: `submission/report/drawio/figs.py`. Đặt generator và output trong thư mục receipt của đợt báo cáo.
3. **Xuất PNG** bằng CLI (`drawio` ở `~/.local/bin`):
   ```
   drawio -x -f png -e -s 2.5 -b 16 -o hinh.png hinh.drawio
   ```
   `-e` nhúng XML nên PNG mở lại sửa được trong draw.io.
4. **Soát**: mở từng PNG bằng Read. Xong khi không còn chữ đè lên đường, icon hay chữ khác, và mọi mũi tên đi đúng chiều luồng.

## Style

Theo cách vẽ các Fig. của bài gốc:

- **Chỉ ghi tên component** dưới icon ("h1 - Victim", "SDN Controller (Ryu)"). IP, MAC, RAM, CPU, phiên bản và tham số chạy để ngoài hình. Tên interface (`s1-eth1`) được phép làm nhãn trên link của topo.
- Icon theo `ICON` trong `dio.py`: server rack (Victim, Honey server màu cam), PC (attacker đỏ, client xanh), switch ô vuông mũi tên, controller vòng tròn mũi tên, IDS kính lúp, database đĩa xếp chồng, document cho tài liệu. Các stencil này có sẵn trong draw.io nên xuất offline được.
- Topo: link vật lý là đường đen dày (`arrow=None, width=3`); luồng logic là mũi tên màu mảnh chạy song song, lệch 8 px. Legend đánh số ở trên cùng (`legend()`): 1 lưu lượng gốc (xanh lá), 2 cảnh báo và phân tích (xanh dương), 3 tạo clone hoặc chuyển phiên (cam), 4 chuyển hướng (đỏ). Chỉ đưa vào legend những bước experiment đó có.
- Sequence: lifeline dọc dày, message là mũi tên ngang, nhãn chữ hoa có nền trắng (`bg="#FFFFFF"`) để lifeline không cắt chữ, vòng số đỏ cho từng bước.
- Nhãn tiếng Việt. Chỉ dùng dấu "-".

## Sửa lỗi bố cục thường gặp

- Nhãn icon đè lên link: bỏ nhãn của icon (`label=""`) và đặt `text()` riêng ở khoảng trống, hoặc đổi `pos` sang phía không có link.
- Nhãn port đè lên đường dọc: dời nhãn vào giữa hai đường dọc, hoặc xuống dưới đường ngang.
- Đường đi vòng qua hộp: đi qua khe giữa hai hộp hoặc vòng ra ngoài mép phải.
- Mũi tên trùng nhau: lệch song song 8 px hoặc gom hai bước vào cùng một hàng.
