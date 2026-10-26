# Audit định nghĩa KS — cùng PCAP, không đổi cơ chế redirection

Theo yêu cầu kiểm lại công thức/cách lấy mẫu KS. Chạy trên mọi scouting native
đã tổng hợp và run1 SSH/H2/MQTT official cũ (chỉ có control H2 tại local).
Không sửa primary CSV, không dùng variant p cao nhất để tự promote.

**Bài công bố:** two-sample KS mỗi500 inter-packet intervals, mọi test p>0.10;
không đặc tả hai mẫu, chiều gói, boundary hoặc cách aggregate Table2.
[Đối chiếu PDF](../../../../docs/paper/measurement-clarifications.md).

**Quy ước ngoài bài của audit:** ma trận khai báo trước chạy:

- Gói bulk mọi TCP, bulk chỉ payload, hoặc cả hai chiều.
- Cross-run theo cửa sổ20s/chunk500 như analyzer hiện tại.
- Cùng run:500 IPI cuối trước boundary và500 đầu sau; thêm fixed-pre500 vs mọi
  post chunk, hoặc từng chunk500 liên tiếp. Boundary xét cả handover_start/done.
- Khoảng có endpoint sau cut được tính post, **giữ IPI băng qua cut**; không xóa
  outage/outlier. Thiếu500 mẫu ghi thiếu, không padding/gom luồng khác.
- Repeat control dùng boundary giả cùng offset thời gian để kiểm false alarm.

Mỗi test kiểm D bằng ECDF thủ công so SciPy; so method exact/auto/asymp, giữ
n=500 và p>0.10. Không hiệu chỉnh/đổi threshold để làm đạt. Dựa
[API SciPy chính thức](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.ks_2samp.html),
phiên bản thực chạy được ghi trong audit.json. Giả định mẫu độc lập/liên tục của
p-value không tự đúng với packet trains có ties/phụ thuộc; không diễn giải p cao
là chứng minh không thể phát hiện.

```bash
python results/trial/exp1_tls/ks_definition_audit_20261026/audit.py
```

windows.csv giữ D/p từng test, summary.csv giữ mọi variant kể cả thiếu mẫu;
audit.json giữ hash PCAP/phiên bản/check công thức. Kết quả audit chưa phải
định nghĩa benchmark của tác giả; không thay primary nếu chưa có căn cứ.
