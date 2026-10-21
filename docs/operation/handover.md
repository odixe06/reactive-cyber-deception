# Bàn giao cho round tiếp theo

Viết lúc dừng phiên **2026-10-22 ~03:00**, khi user khởi động lại máy. Round sau làm theo thứ tự dưới đây; mỗi bước có điều kiện xong. Lệnh: [restart.md](restart.md). Nhật ký các phiên: [session-log.md](session-log.md).

## 0. Việc tay của user sau khi khởi động lại

- Nếu `docker ps` báo permission denied: `sudo setfacl -m u:odixe:rw /var/run/docker.sock`.
- Không cần làm gì với Kaggle: 3 kernel chạy trên Kaggle, không phụ thuộc máy.

## 1. Trạng thái lúc dừng

| Việc | Ở đâu | Trạng thái |
|---|---|---|
| Campaign mạng (`rcd.netexp.campaign`) | máy local | **Đã dừng** (file stop) sau lượt 1 phần đầu. Đã có: Exp1 `one/two/seq_nosat_r1`, Exp4 `one_nosat_r1`, Exp2 `blocking_r1`. Đã xóa để chạy lại (bị trùng thời gian với việc khác trên máy): Exp1 `*_sat_r1`, Exp4 `one_sat_r1`. Chạy lại lệnh là tự bổ sung |
| Exp1 mã hóa + CRIU | code xong, smoke 3 giao thức đạt `session_continues` | chưa vào campaign: chạy lại campaign **với `--tls`** |
| Exp3 v2 Llama-3-8B | `results/exp3/v2/run{1,2}/generations/kaggle-vllm__llama-3-8b-instruct.jsonl` | **xong** 1000 + 1000 |
| Exp3 v2 gpt-oss-20b | Kaggle `odixeuit/rcd-exp3-gptoss-s0`, `-s1` | RUNNING lúc dừng (dự kiến xong ~1–2 h sau push 02:14) |
| Benchmark llama.cpp T4 | Kaggle `minhtrit06/rcd-llamacpp-bench` | RUNNING lúc dừng (~30–40 phút) |
| Exp3 v2 Gemini flash-lite | máy local, tiến trình nền | run 1: 497/1000; quota ngày hết, reset **14:00 giờ VN**; **reboot làm mất tiến trình** → chạy lại lệnh |
| Exp3 v2 Groq gpt-oss run 1 | dừng | 57/1000, giữ làm đối chiếu; thay bằng tự host |
| Watcher Kaggle (`scripts/kaggle_watch.py`) | máy local | mất khi reboot → chạy lại |

Image Docker: `rcd/lab:dev` đã có CRIU 4.3 (bản trước tag `rcd/lab:pre-criu`); `rcd/controller:dev` rebuild 02:2x với chế độ `migrate` + gom `replay_buffer` (hành vi Exp1/2/4 không đổi; 5 lần chạy lượt 1 ở trên dùng image trước đó).

## 2. Việc tiếp theo (theo thứ tự)

1. **Kéo + import gpt-oss.** `python scripts/kaggle_watch.py odixeuit/rcd-exp3-gptoss-s0 odixeuit/rcd-exp3-gptoss-s1` (kéo khi xong), đọc `kaggle/out/rcd-exp3-gptoss-s*/probe.log` (binary release hay source, số slot bật được, `progress`/`RESULT` docs_per_min), rồi `python kaggle/gen_batch_notebook.py --import-dir kaggle/out/rcd-exp3-gptoss-s0 kaggle/out/rcd-exp3-gptoss-s1`. **Xong khi** `results/exp3/v2/run{1,2}/generations/kaggle-llamacpp__gpt-oss-20b.jsonl` mỗi file 1000 dòng, `finish` gần hết `stop`. Thiếu tài liệu: import phần đã có trước; một version kernel mới bắt đầu với `/kaggle/working` trống (không resume từ output cũ), nên phần thiếu cần một kernel chỉ sinh các `doc_id` còn thiếu (chưa có tùy chọn này).
2. **Kết quả benchmark → tài liệu + skill.** Kéo `minhtrit06/rcd-llamacpp-bench`, đọc `bench.json` (docs/min, tok/s, VRAM, lỗi theo cấu hình). Ghi bảng vào [../llm-hosting.md](../llm-hosting.md) §T4 và cập nhật phần "Tối ưu T4×2" của skill `kaggle-llm-hosting` (cấu hình thắng + `SLOTS` mặc định trong `kaggle/gen_batch_notebook.py`). **Xong khi** skill nêu cấu hình đo được tốt nhất kèm số.
3. **Chạy lại campaign có TLS** (nền, `setsid`, lệnh ở [restart.md](restart.md)) và **không chạy việc nặng khác trên máy trong lúc đo**; cần làm việc nặng → `touch results/campaign.stop`. Một lượt (14 cấu hình) ~20 phút. **Xong khi** đạt số lượt user chấp nhận cho phiên (đích 100).
4. **Rà lại phân tích Exp1 mã hóa** (`rcd/netexp/analyze_exp1_tls.py`) trước khi báo cáo Table 2. Smoke (`results/smoke/exp1_tls/`): phiên tiếp tục cả 3 giao thức, không RST, retrans < 0.2 %, nhưng ΔRTT / Δthroughput / KS chưa đạt. Nghi do cửa sổ đo: ssh alert ở 2.4 s (pre-window còn slow-start: 1.6 vs 9.2 Mbit/s); mqtt alert khi controller đếm 880 gói data (Snort đếm PSH/ACK, controller đếm mọi gói có payload); h2 +19 ms. Đối chiếu §4.2.3 của bài (cách chọn cửa sổ trước/sau, KS mỗi 500 IPI) rồi sửa analyzer; dữ liệu thô (pcap) giữ nguyên nên phân tích lại được. **Xong khi** cách chọn cửa sổ ghi trong deviations N14 và áp cho mọi lần chạy.
5. **Exp3 evaluate trên Kaggle GPU** (BERT trên CPU ~2 h/file v2 và làm nhiễu campaign): viết kernel đóng gói corpus v2 + generations thành dataset, chạy `python -m rcd.honeydata.evaluate --corpus … --gen-dir … --out-dir …` cho từng run, kéo `summary`. Làm cho Faker + Llama + gpt-oss trước; Gemini khi đủ 2 × 1000 (~3 ngày quota). **Xong khi** `results/exp3/v2/run{1,2}/` có summary cho mọi model, trung bình 2 run + Fig. 6.
6. **Gemini**: chạy lại generator (tự resume, tự ngủ khi hết quota) mỗi lần máy bật; cần máy bật sau 14:00 VN ~40 phút/ngày.
7. **Báo cáo chính thức** [../results.md](../results.md): bảng trung bình từ `results/exp*/aggregate.csv` (ghi N), Fig. 4/5/6/8, Table 2.

## 3. Vấn đề mở / cần để ý

- `rtt_max` Exp1 ~1.8 s ở mọi lần chạy (thường là message đầu: ARP/học flow) — kiểm `rtt_a1.csv` trước khi báo cáo `rtt_max`; tiêu chí của bài dùng ΔRTT tại attack nên không ảnh hưởng tiêu chí.
- Snort MIGRATE rule tiếp tục alert sau gói 100 (mỗi ~200 gói ở ssh); controller bỏ qua nhờ `on_repeat_alert: ignore` và `migrate_tried` (1 lần CRIU / flow).
- CRIU restore in "Iptables configuration failed" nhưng rc=0, phiên không bị RST (findings).
- Groq 57 tài liệu run 1 chỉ để đối chiếu, không vào trung bình.
