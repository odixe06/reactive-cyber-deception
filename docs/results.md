# Kết quả chính thức

Chỉ các lượt chạy theo cấu hình đã rà soát độ trung thành với bài ([fidelity-audit.md](fidelity-audit.md), chốt 2026-10-21) là kết quả chính thức. Các lượt trước đó chỉ kiểm tra hệ thống hoạt động: [results-trial.md](results-trial.md) (dữ liệu `results/trial/`).

Mỗi bảng báo **giá trị trung bình** qua các lần thử, kèm độ lệch chuẩn và tỉ lệ lần thử đạt từng tiêu chí của bài; số liệu từng lần nằm cạnh dữ liệu thô (`results/exp*/rounds.csv`). Cách chạy lại: [runbook.md](runbook.md).

## Tiến độ

| Thực nghiệm | Cấu hình chính thức | Số lần | Trạng thái |
|---|---|---|---|
| Exp1 không mã hóa (Fig. 4) | 3 ca × 2 môi trường, 250 gói, bắt tay honey lúc alert | 100 / cấu hình | đang chạy: **13–14 lần / cấu hình** (2026-10-22). Không bão hòa: mọi tiêu chí cấu trúc đạt 100 % (alert gói 100, redirect, không mất gói, không RST, cùng IP/MAC, không thêm hop, cùng kích thước); ΔRTT ≤ 3 ms đạt 86 % (one, seq), 68 % (two, tính theo client). Lần trượt: 3–9 ms, riêng rep 13 one/two ~1.5 s (sự cố máy, cần xem). Bão hòa: ΔRTT ≤ 3 ms 0 % (RTT trung bình ~315 ms, bài 200–500 ms) |
| Exp1 mã hóa (Table 2) | SSH-in-TLS, HTTP/2, MQTT; phiên chuyển sang honey bằng CRIU | 100 / giao thức | đang chạy: **13 lần / giao thức**. Phiên tiếp tục 100 %, không RST 100 %; retrans < 0.2 % h2/mqtt 100 %, ssh 69 %; ΔRTT ≤ 3 ms 46–62 %; Δth và KS chưa đạt — **cách chọn cửa sổ trước/sau chưa chốt** (để phiên sau, user 2026-10-22), h2 +3.5 ms / −12 % sau CRIU cần điều tra. pcap thô giữ nguyên |
| Exp2 (Fig. 5) | KVM, blocking, VM 2048 MiB / 1 vCPU, 125 gói | 100 | đang chạy: **13 lần**, mọi tiêu chí của bài đạt 100 %; KPI#2 (clone sẵn sàng) 7.31 ± 0.58 s (bài ~4.8 s), RSS QEMU đỉnh 330 MB, RTT trung vị 152 ms, RTT tối đa ~7.5 s lúc giữ flow |
| Exp3 (Fig. 6) | corpus v2 (PII ≈ 8.5 % số từ), 2 lần sinh × 1000 tài liệu / model | 2 / model | sinh: Llama-3-8B và gpt-oss-20b **xong** 2 × 1000 (Kaggle); Gemini flash-lite run 1 497/1000 (quota ngày). Chấm: Faker + Llama-3 xong (bảng dưới), gpt-oss đang chấm trên Kaggle |
| Exp4 (Fig. 8) | cgroup kiểu Pi 4, 120 gói, 10 host bão hòa | 100 / môi trường | đang chạy: **13 lần / môi trường**. Mọi tiêu chí cấu trúc đạt 100 %; ΔRTT ≤ 3 ms không bão hòa 85 %, bão hòa 0 % |

Trạng thái chi tiết, việc đang chạy: [operation/handover.md](operation/handover.md).

## Exp3 — Honeydata

Đối chứng trên corpus v2 (không phải LLM): baseline Faker FC 0.990, SS_doc 0.929 — nằm trong dải SS 0.90–0.93 của bài (trên corpus v1 chỉ 0.64, xem fidelity-audit).

Trung bình 2 lần sinh × 1000 tài liệu (`results/exp3/v2/run{1,2}/summary.json`; CC = BERT, câu thứ i, tách theo dấu câu; giá trị từng run trong ngoặc):

| Model | FC | CC | SS_doc | SS_corpus | Rò PII | Tài liệu còn placeholder |
|---|---|---|---|---|---|---|
| Llama3 8B (bài) | 0.905 | 0.891 | 0.933 | | | |
| Llama-3-8B-Instruct (Kaggle vLLM) | 0.823 | 0.818 (0.820/0.817) | 0.919 | 0.944 | 0.000 | 530 / 504 |
| Faker (đối chứng) | 0.990 | 0.915 | 0.929 | 0.980 | 0.000 | 0 |

Llama-3 thấp hơn bài ~0.08 FC / ~0.07 CC; hơn nửa tài liệu còn sót placeholder (cần xem trước khi báo cáo). Fig. 6 vẽ khi đủ gpt-oss.
