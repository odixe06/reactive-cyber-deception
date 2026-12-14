---
name: canva-research-slides
description: Dựng slide nghiên cứu trên Canva theo mẫu, phân biệt kết quả công bố với số tái dựng, kiểm tra bảng so sánh, hình draw.io và lời nói sau khi nhập.
---

# Từ báo cáo tới Canva

Đọc bản trình bày hiện hành và báo cáo trước khi viết. Lấy thumbnail bìa, trang nội dung và trang sơ đồ của từng mẫu bằng canva_read_design. Ghi lại tỷ lệ trang, màu nền, kiểu chữ, lề và quy tắc đánh số. Giữ nguyên mẫu khi người dùng muốn tạo mới.

## Kiểm chứng

- Truy nhãn từng cấu hình về định nghĩa trong báo cáo. Ví dụ, “bài báo gốc” đôi khi là tên cấu hình tự chạy. Lấy số Paper từ PDF gốc, ghi số bảng, hình, đơn vị và cách tổng hợp. Đánh dấu giá trị đọc xấp xỉ trên đồ thị.
- Tách đối chiếu Paper và Rebuild khỏi so sánh nội bộ. Với Ablation, ghi cơ chế bị bỏ và so với cấu hình đầy đủ cùng điều kiện. Giữ ô thiếu là “không công bố” hoặc “không đo được”.
- Nêu khác biệt phần cứng, dữ liệu và mốc đối chứng. Khi chỉ trình bày phần trăm, giữ mẫu số trong nguồn tính và nêu quần thể tính tỷ lệ. Tránh tính trung bình độ trễ cho lượt không phản hồi.
- Mỗi thí nghiệm đi từ bố trí đến tiêu chí và kết quả. Dùng hình xuất từ draw.io, giữ nguồn chỉnh sửa. Trong ghi chú giải thích cách chạy, lý do chọn tiêu chí và giới hạn diễn giải.

## Dựng và kiểm tra

Dùng một nguồn nội dung cho tiêu đề, số, lời nói. Với PowerPoint, đặt ghi chú từng trang bằng addNotes của PptxGenJS. Giữ chữ có thể sửa. Mỗi cấu hình giữ một màu kèm tên xuyên suốt. Kiểm tra dấu tiếng Việt, tiêu đề dài và tỷ lệ ảnh.

Khi môi trường hỗ trợ, nhập file bằng canva_import_design_from_url với design_file và intended_design_type là presentation. Mỗi lần nhập tạo thiết kế mới. Nếu chưa rõ trạng thái, kiểm tra kết quả trước khi thử lại. Khi chỉnh bản hiện có, tuân thủ yêu cầu xem trước và phê duyệt của công cụ.

Đọc lại thiết kế theo nhóm trang, lấy thumbnails và presenter_notes. So thứ tự, chữ, số liệu và ghi chú với nguồn. Kiểm tra bảng có xuống dòng hoặc bị cắt sau đổi font. Trả link thiết kế cuối và chỉ rõ bản nháp nếu có.
