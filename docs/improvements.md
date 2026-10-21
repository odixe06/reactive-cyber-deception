# Đề xuất cải tiến (làm sau khi rebuild trung thành xong)

Theo quyết định 2026-10-21: rebuild + đo như bài trước, cải tiến sau. Mỗi đề xuất ghi metric của bài mà nó nhắm tới và cách đo. Trạng thái: chưa làm.

## A. Honeydata — tăng FC / CC / SS (Exp3)

| # | Đề xuất | Nhắm tới | Ý tưởng | Đo |
|---|---|---|---|---|
| A1 | **Sinh giá trị, không sinh tài liệu** | FC, CC, SS, residue | LLM chỉ trả JSON `{placeholder: value}` (giá trị bịa, nhất quán ngữ cảnh); template đã sanitize giữ nguyên cấu trúc, thay giá trị một cách tất định | FC→~1; CC/SS chỉ còn phụ thuộc giá trị PII; residue = 0 |
| A2 | Gợi ý định dạng từ mẫu | FC, SS | Kèm mặt nạ định dạng của giá trị gốc (`999-99-9999`, `+99 9999999999`, số dòng của block thẻ) — không lộ giá trị | ΔFC, ΔSS so với v1 |
| A3 | Kiểm tra + sửa vòng lặp | residue, leak, FC | Phát hiện placeholder sót, lệch số dòng/section, rò giá trị gốc → prompt sửa (tối đa k lần) | residue_docs, leak |
| A4 | Best-of-N + rerank theo metric | FC, CC, SS | Sinh N ứng viên (temperature cao), chọn ứng viên tối đa FC+CC+SS với leak = 0 | Δ trung bình, chi phí ×N |
| A5 | Few-shot theo domain / glossary doanh nghiệp | CC | Ví dụ cặp (template → honeydoc) cùng loại tài liệu; danh mục tên dự án, phòng ban nội bộ | ΔCC |
| A6 | Fine-tune LoRA (bài nêu ở future work) | CC, SS | LoRA trên cặp Mendeley gốc ↔ biến thể Faker/LLM tốt nhất, chạy Kaggle 2×T4 | Δ toàn bộ |
| A7 | Registry thực thể giả xuyên tài liệu | độ tin cậy (ngoài metric bài) | Cùng một nhân viên/dự án giả xuất hiện nhất quán trên nhiều file của một clone | kiểm tra chéo |
| A8 | Bổ sung metric | đánh giá | Tỉ lệ rò PII, discriminator thật/giả, đánh giá người | — |
| A9 | Đa dạng giá trị giả | SS (corpus) | Phát hiện 2026-10-21: LLM lặp giá trị khuôn mẫu (John Smith, 4111 1111 1111 1111, (555) 123-4567, Acme) → `SS_corpus` 0.68 so với Faker 0.90. Gieo "hạt" giá trị (Faker/phân phối thật đã ẩn danh) vào prompt, hoặc A1 + bộ lọc trùng lặp trên toàn corpus | `SS_corpus`, số giá trị duy nhất / tổng |

## B. Stealth redirection — giảm ΔRTT, giữ KS p-value, chịu tải (Exp1/Exp4)

| # | Đề xuất | Nhắm tới | Ý tưởng |
|---|---|---|---|
| B1 | **Chế độ proactive** | latency/CPU/RAM khi bão hòa | Cài flow OVS cho traffic benign/ICMP; chỉ flow tới dịch vụ được bảo vệ đi qua controller → tải ICMP không chạm controller |
| B2 | Pre-warm honey connection | ΔRTT lúc handover (+4–5 ms hiện tại) | Bắt tay sẵn với honey trước khi cắt; lúc cắt chỉ còn dịch + replay |
| B3 | Dịch seq/ack ở data plane | ΔRTT, ΔTh, CPU | eBPF/tc hoặc P4 giữ bảng offset; controller chỉ cài offset |
| B4 | TCP_REPAIR trên honey | ΔRTT ≈ 0, không dịch per-packet | Agent trên honey tạo socket ở chế độ repair với đúng seq/ack/TS của victim → chỉ cần đổi port ra |
| B5 | Định hình jitter | KS p-value | Honey mô phỏng phân phối thời gian phục vụ của victim |
| B6 | Controller đa luồng / phân tán | khả năng mở rộng | os-ken đa tiến trình, ONOS/ODL cluster (bài gợi ý) |

## C. Tầng ứng dụng sau redirect (giao thức có trạng thái, §4.2.3)

| # | Đề xuất | Ý tưởng |
|---|---|---|
| C1 | Replay-synchronized handover | Phát lại toàn bộ byte client từ đầu phiên vào honey (giao thức plaintext tất định: echo, HTTP/1.1, MQTT không TLS) rồi mới nối |
| C2 | Front-end giữ khóa TLS/SSH | Kết thúc TLS/SSH tại proxy deception; chỉ chặng plaintext phía sau được chuyển sang honey |
| C3 | Di trú tiến trình (CRIU) | Chụp tiến trình dịch vụ + socket (TCP_REPAIR) của victim sang clone |

## D. Copy on-demand — KPI#1 / KPI#2 (Exp2, Exp4)

| # | Đề xuất | Ý tưởng |
|---|---|---|
| D1 | Warm pool / suspended clone | Giữ sẵn 1 clone đã boot (paused) → KPI#2 từ hàng giây xuống mili-giây |
| D2 | Container thay VM (bài gợi ý cho IoT) | Docker/LXC clone từ image của victim |
| D3 | Sinh honeydata song song với boot | Gắn ISO honeydata nóng (hotplug) hoặc đồng bộ qua mạng mgmt sau boot |
