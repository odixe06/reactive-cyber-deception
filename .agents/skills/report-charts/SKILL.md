---
name: report-charts
description: Vẽ biểu đồ đánh giá kết quả cho báo cáo bằng matplotlib từ raw và bảng official. Use when a report needs result charts per experiment, a baseline-vs-system comparison, or an ablation summary figure.
---

# Biểu đồ matplotlib cho báo cáo

## Quy trình

1. **Chọn số đo**: mỗi experiment một biểu đồ, chọn số đo then chốt chứng minh hiệu quả (ví dụ CPU controller và RTT theo gói, khoảng khựng khi tạo clone, FC/CC/SS theo mô hình, RTT và CPU khi bão hòa). So Baseline với hệ thống đề xuất. Toàn bộ so sánh ablation gom vào một biểu đồ nhiều panel. Xong khi mỗi biểu đồ trả lời được một câu "cơ chế này cải thiện gì".
2. **Lấy dữ liệu**: chỉ từ campaign official. Đường dẫn raw của từng lượt lấy từ `campaign_run_metrics.csv` (`source_root` + `run`) hoặc thư mục arm của `runs.csv`. Theo gói: `rtt_a1.csv` (cột `i`, `t_send`, `rtt_ms`) ghép `controller/samples.csv` bằng `pd.merge_asof` theo thời gian. Mốc sự kiện: `controller/events.csv` (`alert`, `clone_requested`, `clone_ready`, `handover_done`). Số đã audit chỉ có trong bảng (ví dụ Exp1 mã hóa) thì chép từ AUDITED_REPORT và ghi nguồn trong comment.
3. **Vẽ** bằng env `rcd`: `/home/odixe/Tools/miniconda3/envs/rcd/bin/python script.py`. Mẫu: `submission/report/charts/make_selected_charts.py` (style, màu và biểu đồ từ kết quả official). Đặt script và PNG trong thư mục receipt của đợt báo cáo.
4. **Soát**: mở từng PNG bằng Read. Xong khi legend không đè dữ liệu, nhãn không chồng nhau và số in trên cột khớp bảng trong báo cáo.

## Style

- Màu cố định: Baseline đỏ `#c0392b`, hệ thống đề xuất xanh `#1f5fa8`, ablation cam `#e39a2d`. Vạch hoặc vùng đỏ nhạt đánh dấu gói kích hoạt tấn công.
- Nhãn trục, legend, tiêu đề panel bằng tiếng Việt, font DejaVu Sans. Số thập phân dùng dấu phẩy. Chỉ dùng dấu "-".
- Theo gói: vẽ trung bình qua các lượt; CPU làm mượt 5 gói. Thêm dải phân tán khi cần thì dùng IQR (trung vị, Q1-Q3), vì dải ±SD bị méo trên thang log.
- Chênh lệch nhiều bậc độ lớn (4 422 ms so với 3 ms) thì dùng thang log và in giá trị lên cột.
- Cột có error bar = SD qua các lượt. Panel ghi nhãn "(a)", "(b)"... để chú thích hình trỏ tới.
- Lưu `dpi=200`.
