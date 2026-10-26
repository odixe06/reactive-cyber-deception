# H2: phân rã timing nguồn và đường đi

Chẩn đoán offline trên 12 PCAP đã đo; không tạo traffic, không thay metric chính.
Nguồn: bốn root packet_baseline, single_segment, packet_return,
single_segment_return ngày2026-10-27. Cấu hình/kỹ thuật ngoài bài ở README mỗi root.

## Cách làm

- KS nguồn–nguồn giữa redirect/control và control lặp, cùng cửa sổ20s.
  Offset dùng r_s làm tròn10ms từ comparison; đây là diagnostic, không thay primary.
- Trong từng run: so hai block500IPI kề nhau trên mỗi đoạn1000IPI. Các block không
  là replicate độc lập; không dùng để tăngN hay chứng minh phân phối stationary.
- Ghép **cùng payload packet** bằng sequence+length, first transmission. Dùng arrival
  window20s rồi tìm source trên toàn capture để tránh mất cặp do delay150ms.
  Matched100% trong cả12run. Không lọc các gói có jitter lớn.
- Timestamp integer cùng độ phân giải. Với mỗi cặp liên tiếp:
  `IPI_arrival = IPI_source + diff(path_delay)`; báo variance và covariance đầy đủ.
  Đồng nhất variance chỉ là phép phân rã, không tự chứng minh nguyên nhân nhân quả.

## Kết quả và bài học

GSO1: source-primary trượt19/171, arrival-primary96/171; source-repeat45/171,
arrival-repeat90/171. Timing đường đi làm khác biệt lớn hơn dù medianRTT vẫn gần
150ms. Source cũng còn trượt: không quy toàn bộ lỗi cho netem hoặc migration.

GSO1 control: source std~2.32us, arrival~5.02us, path-increment~4.39us; covariance
không bằng0 nên không cộng variance như các nguồn độc lập. GSO1 redirect tương ứng
~1.73/4.07/3.33us. Repeat có tail lớn hơn; giữ mọi mẫu và confoundCPU đã ghi.
So source/arrival cùng packet trượt171/171 ở hai run đầu: đường đi biến đổi phân
phối có thể đo được; không phải lỗi công thức KS và không chứng minh attack phát hiện
migration (control cũng vậy).

TBF single-frame làm đều đầu ra nhưng pathdelay/feedback đổi nguồn; variance có
covariance âm lớn. Không coi việc giảm outputvariance là thành công nếu queue/RTT
xấu đi. Kế tiếp: headroom capacity đầu ra được chọn trước (5%/10%), đo queue/pathdelay
và source/arrival; giữ workload/metric. Đây là đề xuất tại thời điểm viết, chưa có số
đo cho headroom. Chỉ tiếp sau khi batch mạng hiện hành hoàn tất.

Script: scripts/diagnose_h2_path_20261027.py. Kết quả: decomposition.json.
Không đổi ngưỡngp, kích thước500, loại mẫu hoặc thay primary bằng sourceKS.
