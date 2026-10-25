# TLS native: so sánh phương án và giới hạn tái lập KS

Tổng hợp scouting, **không phải kết quả chính thức**. Mỗi cấu hình/giao thức có
1 redirect + 2 control, cùng host/khối đo cô lập, monitor đồng hồ đạt; không gộp
với WSL. Từng kỹ thuật ngoài bài/lệnh nằm tại README của các folder liên quan.
CSV tổng: `summary.csv`; raw PCAP/log vẫn ở từng phương án, kể cả thất bại.

| Phương án | Proto | Th post (Mbit/s) | ΔTh (%) | KS p min | Kết luận |
|---|---|---:|---:|---:|---|
| VM native, workload cũ | h2 | 11.899 | 0.000 | 4.93e-23 | Không RST/phiên tiếp; KS trượt |
| TCP proxy + CRIU | ssh | 9.564 | −0.002 | 3.01e-33 | RTT/Th/retrans đạt; KS trượt |
| TCP proxy + CRIU | h2 | 11.899 | +0.0001 | 1.29e-100 | RTT/Th/retrans đạt; KS trượt |
| Proxy, 4 stream + duplex | h2 | 43.783 | −0.285 | 3.10e-37 | Th tăng nhờ workload; KS trượt |
| OVS forwarding, 4 stream | h2 | 45.767 | −0.500 | 4.98e-15 | Ryu workload giảm; KS trượt |
| OVS forwarding, 16 stream | h2 | **49.733** | **0.000** | 1.62e-9 | Gần Th Table 2, KS chưa đạt |
| MQTT broker lab tương thích CRIU | mqtt | 1.231 | +0.037 | **0.560** | Mọi metric đạt ở **một** lượt; chưa đủ N |
| Thêm fq pacing | h2 | 48.246 | −2.993 | 6.48e-142 | Cả Th/KS trượt; không chọn |
| Pin process ứng dụng CPU 2 | h2 | 49.733 | −0.0005 | 1.07e-9 | ΔRTT +4.422 ms và KS trượt; không chọn |

Mọi lượt thành công đều không RST, có lưu lượng sau chuyển; nhánh MQTT dùng profile
host ban đầu dump thất bại được giữ trong `tcp_proxy_20261025`, không gọi là thành công.
Lượt lỗi setup AppArmor trước đó có manifest riêng, không xóa. Counter SSH cũ 192
là payload segment do controller đếm, không phải ordinal PSH/ACK của Snort; từ event
mới dùng `alert_seq`/PCAP xác định ordinal, giữ counter controller riêng.

`backend_audits.json` kiểm PCAP private của **8/8** lượt proxy chuyển thành công:
sau `handover_done`, victim không còn payload, honey có payload. Đây là kiểm
backend thực sự chuyển, không chỉ frontend tiếp tục phục vụ ở victim. FQ có 10
segment honey ngay trước event hoàn tất, phù hợp việc agent đổi path rồi trả lời
controller; không dùng event như thời điểm gói đầu tuyệt đối.

## Vì sao chưa chọn TLS làm chính

Giữ ngưỡng bài: **mọi** cửa sổ 500 IPI phải p>0.10. Không đổi sang p median, không
bỏ cửa sổ xấu. OVS+16 stream có p median 0.226 nhưng p min 1.62e-9 trên 171 cửa sổ.
Control–control cùng workload cũng trượt: p min 5.65e-8, p median 0.226, ΔTh 0%.
VM native control–control p min 1.57e-48. MQTT control–control p min 0.00892 dù
redirect–control của cùng lô đạt. Do đó chưa thể quy kết KS trượt chỉ do migration,
và một lượt đạt không đủ chứng minh ổn định.

KS so hai phân phối liên tục của hai mẫu độc lập
([SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.ks_2samp.html));
IPI theo packet train có phụ thuộc và biến thiên scheduler giữa lượt. Đây là giới
hạn diễn giải, **không dùng để xóa tiêu chí trượt**. Bài không công bố cách ghép mẫu
KS/cách aggregate/raw PCAP; code tác giả hiện công khai vẫn không có TLS/KS workload.
Muốn đối chiếu chính xác còn cần artefact/kịch bản Table 2 của tác giả.

Yêu cầu mọi cửa sổ cùng đạt còn phụ thuộc số phép thử: nếu 171 p-value độc lập
và phân phối đều dưới giả thuyết không, xác suất tất cả >0.10 là 0.9^171, khoảng
1.5e-8. IPI thực tế không độc lập nên đây chỉ là minh họa, không phải xác suất
ước lượng cho PCAP này. Vẫn giữ tiêu chí đang dùng; cần tác giả làm rõ cách lấy
mẫu/aggregate trước khi đối chiếu con số p duy nhất của Table 2.

Thử nghiệm đã xử lý được nhiều nguyên nhân độc lập: giới hạn HTTP/2 một stream,
shaping sai chiều tải, packet-in/out Ryu và chuyển toàn VM. Th/RTT đã gần bài;
**KS strict vẫn mở**, không tuyên bố tái lập đầy đủ, không promote chọn lượt đẹp.
