# Bàn giao cho round tiếp theo

Viết lúc dừng phiên **2026-10-22 ~07:20**, khi user tắt máy. Round sau làm theo thứ tự dưới đây; mỗi bước có điều kiện xong. Lệnh: [restart.md](restart.md). Nhật ký các phiên: [session-log.md](session-log.md).

Quy tắc vận hành (chi tiết [../decisions.md](../decisions.md)):
- Kernel Kaggle phải tự dừng (cell `GUARD`, skill `kaggle-notebook`).
- Máy local RAM ~10 GB: việc nặng chạy **tuần tự**. Campaign chạy một mình, không kèm watcher hay phân tích nền; poll Kaggle bằng tay.

## 0. Việc tay của user sau khi bật máy

- Nếu `docker ps` báo permission denied: `sudo setfacl -m u:odixe:rw /var/run/docker.sock`.
- Không cần làm gì với Kaggle: kernel còn chạy có guard 20 phút, tự kết thúc.

## 1. Trạng thái lúc dừng

| Việc | Ở đâu | Trạng thái |
|---|---|---|
| Campaign mạng (`rcd.netexp.campaign --reps 100 --tls`) | máy local | **Đã dừng** bằng file stop lúc 07:14. Đã có **13 lượt** đủ 14 cấu hình (lượt ≤ 10 thêm `_hscut`), cộng `one/two/seq_nosat_r14`. Chạy lại lệnh thì tự bổ sung từ `exp1 one_sat_r14` |
| Phân tích mạng | `results/exp{1,2,4,1_tls}/{rounds,aggregate}.csv`, hình Fig. 4/5 | chạy lúc 07:15 trên 13–14 lượt; tóm tắt ở [../results.md](../results.md) |
| Exp3 v2 sinh | `results/exp3/v2/run{1,2}/generations/` | Llama-3 (`kaggle-vllm__…`) và gpt-oss (`kaggle-llamacpp__gpt-oss-20b.jsonl`) **xong** 1000 + 1000. Gemini run 1: 497/1000. Groq 57 (chỉ đối chiếu) |
| Exp3 v2 chấm | `results/exp3/v2/run{1,2}/summary.json` + `metrics/` | Faker + Llama-3 **xong** |
| Exp3 chấm gpt-oss | Kaggle `takids1909/rcd-exp3-eval` v2 | **RUNNING** lúc dừng: push 07:15, ~8 phút, guard 20 phút |
| Gemini generator | máy local | không chạy: quota ngày reset **14:00 giờ VN**, máy tắt trước đó |

## 2. Việc tiếp theo (theo thứ tự)

1. **Kéo + import điểm gpt-oss.**
   - Lệnh: `python scripts/kaggle_watch.py takids1909/rcd-exp3-eval`, rồi `python kaggle/eval_notebook.py --import-dir kaggle/out/rcd-exp3-eval` (gộp vào summary đã có).
   - **Xong khi:** `summary.json` của cả 2 run có `kaggle-llamacpp__gpt-oss-20b`.
   - Sau đó thêm 2 mục `LABELS` cho Llama/gpt-oss tự host trong `rcd/honeydata/plot.py`, rồi vẽ Fig. 6 từ trung bình 2 run.
2. **Campaign tiếp** (nền, `setsid`, lệnh ở [restart.md](restart.md)).
   - Một lượt có TLS ~19–22 phút, tức ~3 lượt/giờ.
   - **Xong khi** đạt số lượt user chấp nhận (đích 100).
   - Mỗi khi dừng: chạy 4 analyzer (tổng < 1 phút), cập nhật [../results.md](../results.md).
3. **Chốt cách đo Exp1 mã hóa (Table 2).** User để phiên này, cần **hỏi user chọn cách** trước khi sửa analyzer.
   - Vấn đề: cửa sổ trước/sau trong cùng lần chạy lệch, vì alert gói 100 tới khi ssh còn slow-start (th pre 1.5 vs post 8.3 Mbit/s).
   - Đề xuất A (khuyên dùng): thêm lần đối chứng không redirect cho mỗi giao thức; pre = lần đối chứng, post = lần redirect, cùng cửa sổ thời gian. Mỗi lượt campaign thêm ~3.5 phút.
   - Đề xuất B: cùng lần chạy, bỏ phần slow-start.
   - **Xong khi** cách chọn ghi trong deviations N14 và áp cho mọi lần chạy (pcap thô giữ nguyên).
4. **Điều tra h2 sau CRIU** (cũng để phiên này).
   - Hiện tượng: RTT +3.5 ms trung bình (smoke +19 ms), throughput −12 %, KS p ≈ 0.
   - Nghi: socket restore mất trạng thái quick-ACK, ACK trễ làm RTT đo qua TS-echo tăng.
   - Cách thử: so ACK delay của server trước và sau restore trong pcap; thử `TCP_QUICKACK` hoặc tắt delayed-ACK trong netns honey.
   - Cần dừng campaign khi thử.
5. **Xem placeholder sót ở Llama-3** (530 / 504 trên 1000 tài liệu có `residue`; FC 0.823 so với 0.905 của bài).
   - Đọc vài tài liệu trong `results/exp3/v2/run1/metrics/kaggle-vllm__llama-3-8b-instruct.csv` (cột `residue` > 0) cùng output tương ứng.
   - **Xong khi** biết nguyên nhân và ghi vào [../findings.md](../findings.md).
6. **Gemini**: chạy lại generator (tự resume, tự ngủ khi hết quota) mỗi lần máy bật sau 14:00 VN. Khi đủ 2 × 1000, chấm bằng `kaggle/eval_notebook.py`.
7. **Báo cáo chính thức** [../results.md](../results.md): bảng trung bình (ghi N, kèm trung vị cho ΔRTT), Fig. 4/5/6/8, Table 2.

## 3. Vấn đề mở / cần để ý

- **ΔRTT tại attack:** rep 13 ca one/two không bão hòa ~1.5 s, cả hai trong cùng lượt (lúc ~06:5x), nên nghi sự cố máy. Các lần trượt khác ở 3–9 ms. Trung bình bị outlier kéo, nên báo cả trung vị và tỉ lệ đạt.
- **`rtt_max` Exp1 ~1.8 s** (message đầu): kiểm `rtt_a1.csv` trước khi báo cáo.
- **Snort MIGRATE alert lặp sau gói 100:** controller bỏ qua nhờ `on_repeat_alert: ignore` và `migrate_tried`.
- **ssh retrans < 0.2 % chỉ đạt 69 %:** xem cùng bước 3.
- **Ngân sách Kaggle** lấy từ tốc độ đo, lưu ở `DOCS_PER_MIN` / `SETUP_MIN` (`kaggle/gen_batch_notebook.py`) và `BUDGET_MIN` (`kaggle/eval_notebook.py`). Đo được tốc độ mới thì cập nhật.
