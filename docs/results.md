# Kết quả chính thức

Chỉ các lượt chạy theo cấu hình đã rà soát độ trung thành với bài ([fidelity-audit.md](fidelity-audit.md), chốt 2026-10-21) là kết quả chính thức. Các lượt trước đó chỉ kiểm tra hệ thống hoạt động: [results-trial.md](results-trial.md) (dữ liệu `results/trial/`).

Mỗi bảng báo **giá trị trung bình** qua các lần thử, kèm độ lệch chuẩn và tỉ lệ lần thử đạt từng tiêu chí của bài; số liệu từng lần nằm cạnh dữ liệu thô (`results/exp*/rounds.csv`). Cách chạy lại: [runbook.md](runbook.md).

## Tiến độ

| Thực nghiệm | Cấu hình chính thức | Số lần | Trạng thái |
|---|---|---|---|
| Exp1 không mã hóa (Fig. 4) | 3 ca × 2 môi trường, 250 gói, bắt tay honey lúc alert | 100 / cấu hình | đang chạy (campaign xen kẽ): lượt 1 có 3 ca không bão hòa — mọi tiêu chí của bài đạt, ΔRTT tại attack 1.1–2.8 ms |
| Exp1 mã hóa (Table 2) | SSH-in-TLS, HTTP/2, MQTT; phiên chuyển sang honey bằng CRIU | 100 / giao thức | CRIU xong; smoke 3 giao thức: phiên tiếp tục, không RST, retrans < 0.2 %; ΔRTT/Δth/KS chưa đạt → rà cách chọn cửa sổ đo trong phân tích (pcap thô giữ nguyên, phân tích lại được) |
| Exp2 (Fig. 5) | KVM, blocking, VM 2048 MiB / 1 vCPU, 125 gói | 100 | đang chạy: lần 1 mọi tiêu chí của bài đạt; KPI#2 (clone sẵn sàng) 6.8 s (bài ~4.8 s), RTT tối đa 7 s lúc giữ flow |
| Exp3 (Fig. 6) | corpus v2 (PII ≈ 8.5 % số từ), 2 lần sinh × 1000 tài liệu / model | 2 / model | Llama-3-8B **xong** 2 × 1000 (Kaggle vLLM); gpt-oss-20b đang chạy (Kaggle llama.cpp, 2 kernel); Gemini flash-lite run 1 497/1000 (quota ngày) |
| Exp4 (Fig. 8) | cgroup kiểu Pi 4, 120 gói, 10 host bão hòa | 100 / môi trường | đang chạy: 1 lần không bão hòa |

Trạng thái chi tiết, việc đang chạy: [operation/handover.md](operation/handover.md).

## Exp3 — Honeydata

Đối chứng trên corpus v2 (không phải LLM): baseline Faker FC 0.990, SS_doc 0.929 — nằm trong dải SS 0.90–0.93 của bài (trên corpus v1 chỉ 0.64, xem fidelity-audit).
