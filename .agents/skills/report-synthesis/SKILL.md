---
name: report-synthesis
description: Tổng hợp nội dung báo cáo đồ án theo bố cục bài báo gốc từ evidence official của repo. Use when writing or restructuring the report text, mapping the paper's sections onto the rebuild, choosing baseline/full/ablation numbers, or writing citations and the reference list.
---

# Tổng hợp nội dung báo cáo

## Nguồn

- Bài gốc: PDF ở gốc repo. Dump text và danh sách đề mục bằng PyMuPDF (`/home/odixe/Tools/miniconda3/envs/rcd/bin/python`, `import pymupdf`); render các trang có Fig. bằng `pdftoppm -r 90` để xem cách trình bày.
- Hệ thống của nhóm: `CONTEXT.md`, rồi `docs/architecture.md`, `experiments/*/README.md`, code trong `lab/` và `controller/` khi cần chi tiết topo.
- Số liệu: chỉ campaign trong `results/official/README.md` (REPORT/AUDITED_REPORT, `campaign_run_metrics.csv`, `runs.csv`, `aggregate.csv`). Bỏ qua `archive/` và `results/trial/`.

## Bố cục

Giữ **đủ mọi đề mục của bài gốc**, cùng số thứ tự: Tóm tắt, Từ khóa, 1 Giới thiệu, 2 Tổng quan (2.1 đến 2.4 kèm bảng so sánh), 3 Thiết kế (3.1 kiến trúc, 3.2 chuyển hướng kèm thuật toán, 3.3 nhân bản và honeydata), 4 Thực nghiệm (mở đầu liệt kê các experiment, 4.1 thiết lập, mỗi experiment có tiểu mục settings và results), 4.6 Ablation, 5 Thảo luận, 6 Kết luận và hướng phát triển, Tính sẵn có của dữ liệu, Tài liệu tham khảo.

- Phần bài gốc đã trình bày (tổng quan, động cơ): rút gọn nhưng giữ ý tổng quan.
- Giới thiệu: ba đoạn ngắn theo trình tự bối cảnh nghiên cứu, hạn chế của nghiên cứu hiện tại, phương pháp đề xuất; kết bằng một câu giới thiệu các mục. Đóng góp nằm gọn trong đoạn phương pháp, không tách thành danh sách.
- Phương pháp và experiment: thay bằng cái nhóm đã xây, trình bày như hệ thống của nhóm. Bài gốc chỉ xuất hiện như một tài liệu tham khảo trong 2.4 và trong định nghĩa Baseline.
- Mỗi experiment so sánh **Baseline** (bản dựng lại theo bài gốc) với **hệ thống đề xuất**. Không đưa số liệu của chính bài gốc.

## Quy tắc viết

- Văn phong học thuật như phần Tóm tắt user đã viết. Nếu trang Notion đã có đoạn do user sửa, giữ nguyên đoạn đó.
- Chỉ ghi tên component và cơ chế. Chi tiết môi trường (kernel, `/dev/kvm`, CPU pin, quota, port, khối chạy lại, ngưỡng housekeeping) để ngoài báo cáo. Một dòng phần cứng máy chạy như bài gốc là đủ.
- Gọi cơ chế bằng tên mô tả ("cache flow ICMP", "sổ đăng ký entity"); nhãn nội bộ kiểu module T*, H, L, O... để ngoài báo cáo.
- Dấu gạch: chỉ dùng "-". Số thập phân dùng dấu phẩy, nghìn cách bằng khoảng trắng ("4 016,37").
- Không có mục lục.
- Số liệu dạng mean ± SD qua các lượt, ghi N. Tỉ lệ đạt ghi "k/N".
- Ablation: mỗi case một bảng 3 cột **Baseline | Full | Ablation**. Chỉ chọn 3-4 case có cải thiện rõ. Ô không đo được ghi "không đo được" hoặc "chưa đo", kèm một câu lý do.
- Nêu cả kết quả chưa đạt và giới hạn đánh giá trong mục 5.

## Hình và biểu đồ

- Hình draw.io (skill `report-drawio`): kiến trúc, sequence chuyển hướng, pipeline honeydata, topo của từng experiment.
- Biểu đồ matplotlib (skill `report-charts`): khoảng **một biểu đồ ý nghĩa nhất cho mỗi experiment**, chọn số đo then chốt chứng minh hiệu quả (so Baseline với hệ thống), cộng **một biểu đồ ablation**. So sánh ablation chỉ nằm ở biểu đồ ablation. Experiment nào đã có bảng kiểu Table của bài gốc thì có thể chỉ cần bảng.
- Đánh số "Hình n" và "Bảng n" theo thứ tự xuất hiện.

## Trích dẫn

- Trong bài ghi `[n]`, đánh số theo thứ tự xuất hiện lần đầu.
- Mỗi mục trong Tài liệu tham khảo kết thúc bằng hyperlink: DOI (`https://doi.org/...`), arXiv hoặc trang chính thức.
- Tra DOI theo tiêu đề qua Crossref `https://api.crossref.org/works?rows=1&query.bibliographic=<tiêu đề>` với User-Agent chung; nghỉ 3 s giữa các lần khi gặp 429. Kiểm tiêu đề trả về khớp trước khi dùng.
