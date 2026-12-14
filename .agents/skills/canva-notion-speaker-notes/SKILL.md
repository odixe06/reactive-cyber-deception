---
name: canva-notion-speaker-notes
description: Đồng bộ slide Canva với lời thuyết trình trên Notion theo từng cặp hai cột. Dùng khi chuẩn bị bản tập nói hoặc cập nhật trang đã có theo bộ slide.
---

# Đồng bộ slide và lời nói

Xác định thiết kế cuối và trang đích được phép sửa. Đọc Canva theo số trang, lấy thumbnail và presenter_notes. Dùng bản xuất độ phân giải cao nếu có và đã kiểm tra khớp Canva. Không lưu URL ảnh ký tạm vào Notion.

Đọc trang Notion và đặc tả Markdown của connector. Giữ nội dung tự sửa, hình gốc, thuộc tính và các trang con. Kiểm lại thay đổi trước khi ghi. Nếu chỉ sửa vài trang, cập nhật đúng khối. Chỉ thay toàn nội dung khi phạm vi cho phép và đã bảo toàn phần cần giữ.

## Bố cục

Mỗi trang có tiêu đề đánh số và một cặp cột riêng để lời dài không đẩy lệch các slide sau. Ví dụ với ảnh đã tải lên

```html
## 01 · Tên slide
<columns>
<column ratio="55">
![Slide 1](file-upload://UPLOAD_ID)
</column>
<column ratio="45">
**Lời trình bày**

Giải thích hình theo thứ tự đọc, lý do chọn phép đo và kết luận có giới hạn.
</column>
</columns>
```

Dùng notion_create_file_upload cho từng file, gửi theo đúng phương thức, header và trường form được trả về. Xác minh trạng thái từng ảnh trước khi ghi. Không lưu token vào repo. Tái sử dụng nguồn notion-file-block của ảnh còn giữ. Với connector yêu cầu new_str cho replace_content, truyền Markdown vào new_str. Cập nhật full_width riêng bằng update_properties nếu cần.

Đọc lại, đếm cặp cột, ảnh và tiêu đề. So từng đoạn với ghi chú tương ứng, bỏ số trang tự động khi so. Xác minh các tỷ lệ, tên cấu hình và nguồn ảnh ở trang vừa cập nhật. Trả liên kết trang đã sửa và báo khác biệt còn lại.
