# Quyết định đã chốt với user

Mới nhất ở trên. Mỗi dòng ghi ngày chốt; khi một quyết định đổi, sửa dòng đó (không thêm dòng mâu thuẫn). Chi tiết bài vs rebuild: [fidelity-audit.md](fidelity-audit.md); lựa chọn kỹ thuật kèm lý do: [deviations.md](deviations.md).

| Chủ đề | Quyết định | Ngày |
|---|---|---|
| NTP trong phiên đo | User cho phép dừng `systemd-timesyncd` **suốt phiên đo**, giữ đồng bộ Hyper-V và clocksource hiện tại; chỉ đo khi kiểm đồng hồ đạt, **tự bật lại NTP khi campaign dừng/lỗi**. Không đổi cấu hình auto-start. Trước đó đã hoàn tất phép thử dừng 90 s rồi bật lại | 2026-10-24 |
| Phiên mạng 2026-10-24 | User cho chạy lại `exp4 one_nosat_r2`, `exp4 one_sat_r2`, `exp1 seq_sat_r2`, `exp1_tls mqtt_r3`, `exp1_tls_ctrl h2_r3`, rồi tiếp tục campaign tới 100 lượt/cấu hình; **giữ Gemini dừng**. Sau phát hiện task nền, user yêu cầu thử 1 lần so số đo trước; phép thử lưu trial, chưa thay 5 lượt chính thức | 2026-10-24 |
| Tài liệu | `CONTEXT.md` chỉ là **chỉ mục** hướng dẫn đọc; nội dung nằm trong `docs/`. Trạng thái vận hành gần nhất (việc đang chạy, sổ kernel Kaggle, việc tay, lệnh khởi động lại) ở [operation/](operation/) (commit, kèm tên account Kaggle). Quy tắc: skill `project-docs` | 2026-10-22 |
| Đồng hồ WSL | Trước mọi lần đo mạng: clocksource **`hyperv_clocksource_tsc_page`** (đặt qua container privileged `rcd-lab`, user cho phép; mất khi reboot → [operation/restart.md](operation/restart.md)). Với `tsc`, giờ hệ thống nhảy +2–4 s mỗi ~35 s khi có tải | 2026-10-23 |
| Chạy lại mạng | Mọi lượt Exp1/2/4/Exp1-mã-hóa trước 2026-10-23 13:00 dính nhảy giờ → chuyển sang `results/trial/<exp>/pre_clockfix/`; campaign **chạy lại từ lượt 1** | 2026-10-23 |
| Kaggle tự dừng | User thường vắng mặt, không dừng tay được: mọi kernel tự host **tự kết thúc** khi hết ngân sách giờ (set-up + công việc theo tốc độ đo × 1.3) hoặc 20 phút không có tài liệu xong; không phí quota GPU. Cơ chế: cell `GUARD` (skill `kaggle-notebook`) | 2026-10-22 |
| Máy local | RAM hạn chế (~10 GB): việc nặng chạy **tuần tự**, một việc một lúc; campaign đo mạng chạy một mình, không kèm watcher/phân tích nền | 2026-10-22 |
| Script dùng chung | `scripts/` ở gốc repo, **chỉ local** (gitignore): helper Kaggle `scripts/kaggle/`, `scripts/kaggle_watch.py` | 2026-10-22 |
| Kaggle | Chỉ theo dõi / báo cáo các kernel **dự án này đã push** (ghi trong [operation/kaggle-runs.md](operation/kaggle-runs.md)); session của dự án khác trên cùng account bỏ qua. Host trên 2×T4 (15 GB/card) theo phương án tối ưu đã đo, ghi trong skill `kaggle-llm-hosting` | 2026-10-22 |
| Campaign mạng | Chạy **xen kẽ** (`rcd.netexp.campaign`): mỗi lượt chạy 1 lần mọi cấu hình, đích **100 lần / cấu hình**; mỗi phiên máy bật được bao nhiêu lượt thì chạy, phiên sau chạy tiếp. Báo cáo ghi rõ N hiện có | 2026-10-22 |
| Demo | Có hướng dẫn tự chạy lại từng demo bằng tay để quay video: [demo.md](demo.md) | 2026-10-22 |
| Git | Repo private qua `gh`; **commit/push không có dòng co-author / "Generated with Claude"**; **tách nhiều commit theo việc** cho dễ đọc; push sau khi test xong | 2026-10-22 |
| Định hướng | **Chỉ build theo bài báo.** Ưu tiên: chữ trong bài → hình/bảng → code tác giả → lựa chọn rebuild (ghi lý do). Bỏ khỏi đánh giá: Qwen3/Mistral, cải tiến A1–A9 ([improvements.md](improvements.md) chỉ tham khảo), Exp2 có honeydata, metric phụ | 2026-10-21 |
| Kết quả chính thức | Chỉ các lượt chạy theo cấu hình đã rà soát (từ 2026-10-21). Mọi kết quả trước = **chạy thử** → `results/trial/`, [results-trial.md](results-trial.md), không so với bài | 2026-10-21 |
| Số lần chạy | Mạng: **100 lần / cấu hình** (Exp1 6 cấu hình, Exp1-TLS 3, Exp2 1, Exp4 2), ghi số liệu + tiêu chí của bài **từng lần** (`rounds.csv`), báo cáo **trung bình** (± SD, tỉ lệ đạt; `aggregate.csv`). Exp3: **2 lần sinh × 1000 tài liệu / model** | 2026-10-21 |
| Số gói mỗi lần | Theo trục x của hình: **Exp1 250** (Fig. 4), **Exp2 125** (Fig. 5), **Exp4 120** (Fig. 8) | 2026-10-21 |
| Exp1 handover | **Bắt tay với honey lúc alert** (như code tác giả), dùng lại lúc cắt; `RCD_HANDSHAKE_AT_ALERT=0` = cách cũ (bắt tay lúc cắt), chạy 10 lượt đầu để so (tag `_hscut`) | 2026-10-21 |
| Exp1 mã hóa (Table 2) | Phiên tiếp tục bằng **live migration VM (QEMU/KVM)**: dịch vụ chạy trong VM victim, lúc alert migrate sang VM chờ trên cổng honey (`lab/exp1_tls_vm.py --profile basic`; cơ chế ngoài bài, ghi rõ trong báo cáo). Đo: mỗi lượt 1 lần redirect + 1 lần **đối chứng** (alert chỉ ghi), so cùng cửa sổ [r, r+20 s], RTT = **trung vị**; báo trung bình ± CI qua N lượt. CRIU (2026-10-21) bỏ vì h2 −27 % throughput (findings) | 2026-10-23 |
| Table 2 KS | Giữ đúng bài: KS trên từng cửa sổ 500 IPI (redirect so với đối chứng), đạt khi **mọi p > 0.10**; báo tỉ lệ đạt như đo được. Nhiễu control-vs-control (ssh, h2 cũng trượt) chỉ ghi ở findings, không đổi tiêu chí | 2026-10-23 |
| Exp3 đầu vào / hậu xử lý | Mọi model nhận **cùng prompt, cùng template, cùng `clean_output`**. Lỗi do model (sót placeholder, thêm câu dẫn + thẻ `<document>`) **không sửa**, chỉ báo cáo | 2026-10-23 |
| Lượt bị tải nền | Lượt chính thức bị tải nền trên host (vd. Exp2 r1–r2 2026-10-23) → chuyển vào trial và chạy lại, để mọi lượt cùng trạng thái máy | 2026-10-23 |
| Exp2 | **Blocking** (giữ flow tới khi clone sẵn sàng, như chữ của bài + code tác giả); VM clone **2048 MiB / 1 vCPU** | 2026-10-21 |
| Exp3 corpus | **v2** = 1000 tài liệu v1 + đoạn văn 10-K thật từ **EDGAR-CORPUS** (HF `eloukas/edgar-corpus`, 2020/test) tới khi PII ≈ 8.5 % số từ (SS của bài ngụ ý 7–10 %; v1 có 43 % nên SS tối đa ~0.64). v1 giữ làm tham chiếu | 2026-10-21 |
| Exp3 model | Llama-3-8B-Instruct = `NousResearch/Meta-Llama-3-8B-Instruct` (mọi file trùng bản meta-llama; Llama 3 Community License) tự host Kaggle; GPT-3.5 → `openai/gpt-oss-20b` **tự host Kaggle** (llama.cpp, GGUF MXFP4 gốc) thay Groq free (~32 ngày cho 2 run); Gemini 1.5 Pro → `gemini-3.5-flash-lite`. max_tokens 4096 trên v2 | 2026-10-21 |
| Kaggle account | Được **xoay các account** trong `~/.kaggle/accounts/` (lệnh theo tiến trình qua `scripts/kaggle/kaggle_as.py`; báo account nào chạy kernel nào). **Mỗi account tối đa 2 GPU session cùng lúc**; slot có thể bị dự án khác chiếm. User không lo quota | 2026-10-21 |
| Môi trường | Mọi module bằng **Docker** (`compose.yaml`); conda env **`rcd`** (Python 3.11); KVM cho clone; RPi giả lập cgroup | 2026-10-20 |
| Docs | Hướng dẫn chạy lại test, ghi rõ **công cụ dùng để test** ([runbook.md](runbook.md)) | 2026-10-20 |
| Giao tiếp | Tiếng Việt, ngắn gọn; hỏi khi chưa chắc; việc tay thì đưa lệnh cho user; log chi tiết để dễ xác định lỗi | 2026-10-20 |
