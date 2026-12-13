---
name: report-notion
description: Viết hoặc cập nhật báo cáo lên một trang Notion, upload hình và kiểm tra lại trang. Use when publishing report text, images or tables to Notion, or when replacing an existing report page.
---

# Đăng báo cáo lên Notion

## Quy trình

1. **Đọc trang hiện tại** (`notion-fetch`). Ghi lại đoạn nào user đã tự sửa (so với bản lần trước) để giữ nguyên. Kiểm trang không có child page hay database trước khi `replace_content`.
2. **Upload ảnh**: mỗi PNG gọi `notion-create-file-upload` (tên file ASCII, ví dụ `h01_kien_truc.png`), rồi trong vòng thời hạn của URL gửi đúng một POST:
   ```
   curl -s -o /dev/null -w '%{http_code}' -X POST "<upload_url>" \
     -H "authorization: Bearer <token>" -F "file=@<file>;filename=<tên>;type=image/png"
   ```
   Xong khi mọi ảnh trả `200`. Ảnh đã có trên trang thì dùng lại nguồn `notion-file-block://...` lấy từ lần fetch, khỏi upload lại.
3. **Soạn markdown** thành một file trong scratchpad. Kiểm ký tự gạch: `grep -n "[–—―‒→]"` phải trả về rỗng.
4. **Ghi trang**: `notion-update-page` với `replace_content`, `allow_async: false`, nội dung là file vừa soạn.
5. **Đọc lại**: fetch trang (kết quả lớn được lưu ra file, đọc bằng `jq` hoặc Python). Xong khi đếm đủ số ảnh, đủ mọi đề mục, đủ bảng và đủ link tài liệu tham khảo như bản soạn.

## Cú pháp Notion-flavored markdown

- Ảnh có chú thích: `![Hình n. Chú thích.](file-upload://<file_upload_id>)`.
- Bảng: bảng markdown thường. Ô trống ở cột đầu cho các dòng con của cùng một số đo.
- Công thức: khối `$$ ... $$` trên dòng riêng; trong câu dùng `$...$`.
- Thuật toán và listing: khối code ba dấu backtick, dòng đầu ghi "Thuật toán 1. ..." hoặc "Listing 1. ...".
- Ký tự cần escape: `\[n\]` cho trích dẫn, `\|` trong bảng, `\<` trước số.
- Đậm và nghiêng trong đoạn: `<b>...</b>`, `<i>...</i>`. Mã: `<code>...</code>`.
- Tài liệu tham khảo: mỗi mục một đoạn, kết thúc bằng `[url](url)`.
