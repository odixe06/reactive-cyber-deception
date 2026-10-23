# Bàn giao cho round tiếp theo

Viết lúc dừng phiên **2026-10-23 ~21:10**. Round sau làm theo thứ tự dưới đây; mỗi bước có điều kiện xong. Lệnh: [restart.md](restart.md). Nhật ký các phiên: [session-log.md](session-log.md).

Quy tắc vận hành (chi tiết [../decisions.md](../decisions.md)):
- Kernel Kaggle phải tự dừng (cell `GUARD`, skill `kaggle-notebook`).
- Máy local RAM ~10 GB: việc nặng chạy **tuần tự**. Campaign chạy **một mình**: không phân tích, vẽ, đọc file lớn hay watcher song song (tải nền làm hỏng số đo, findings Exp2). Poll Kaggle bằng tay.
- Campaign và Gemini **chỉ chạy khi user báo**.
- Kết quả chính thức chỉ nằm trong `results/official/`; mọi lần chạy thử hoặc sai kỹ thuật vào `results/trial/<thí nghiệm>/<đợt>/` và thêm một dòng vào [results/trial/README.md](../../results/trial/README.md).

## 0. Việc tay của user sau khi bật máy

- **Đặt lại clocksource** sau mỗi lần khởi động WSL, **trước khi chạy campaign** (lệnh ở [restart.md](restart.md)). Kiểm: `cat /sys/devices/system/clocksource/clocksource0/current_clocksource` phải ra `hyperv_clocksource_tsc_page`. Nếu còn `tsc`, đồng hồ nhảy +2–4 s mỗi ~35 s và số đo mạng hỏng.
- Nếu `docker ps` báo permission denied: `sudo setfacl -m u:odixe:rw /var/run/docker.sock`.
- Không có kernel Kaggle nào đang chạy.

## 1. Trạng thái lúc dừng

| Việc | Ở đâu | Trạng thái |
|---|---|---|
| Campaign mạng (`rcd.netexp.campaign --reps 100 --tls`) | `results/official/exp{1,1_tls,1_tls_ctrl,2,4}` | **Dừng** 20:53 (user: chỉ chạy tiếp khi user báo). Đủ **5 lượt** mọi cấu hình (Exp2 r1–r2 đã chạy lại 20:5x), cộng `exp1 one_nosat{,_hscut}_r6`. Các lần đo khác của lượt 6 (16:35–16:54, bị tải nền) đã chuyển vào `results/trial/*/host_load/`; chạy lại lệnh thì campaign tự bổ sung lượt 6. Một lượt ~27 phút |
| Phân tích mạng | `results/official/exp*/{rounds,aggregate}.csv`, log `results/logs/analyze_*.log` | chạy lại 21:0x trên 5 lượt; số tạm ở [../results.md](../results.md) |
| Gemini generator | máy local | **dừng theo yêu cầu user** (2026-10-23 16:4x); chỉ chạy lại khi user báo |
| Exp3 v2 sinh | `results/official/exp3/v2/run{1,2}/generations/` | Llama-3, gpt-oss, Faker xong 2 × 1000. Gemini run 1: đủ 1000 (doc lỗi d0508 đã chạy bù lúc 16:35, file 1001 dòng: dòng lỗi cũ vẫn còn; `eval_notebook.py` assert 1000 dòng → bỏ dòng lỗi trước khi chấm). Gemini run 2: **500/1000**, quota ngày hết |
| Exp3 v2 chấm | `summary.json` + `metrics/` | Faker, Llama-3, gpt-oss xong |

Ghi chú: job Gemini hẹn 14:02 dùng đường dẫn cũ `results/exp3/`, sinh 500 tài liệu cho run 2 ở đó; đã chuyển vào `results/official/exp3/v2/run2/` (ghi trong `results/official/exp3/v2/logs/gemini.log`). Lệnh trong [restart.md](restart.md) đã đúng đường dẫn mới.

## 2. Việc tiếp theo (theo thứ tự)

1. **Campaign tiếp — chờ user báo** (nền, `setsid`, lệnh ở [restart.md](restart.md)), sau khi đặt clocksource.
   - **Xong khi** đạt số lượt user chấp nhận (đích 100; ~2.2 lượt/giờ).
   - Mỗi khi dừng: chạy 4 analyzer tuần tự (Table 2 ~50 s, các cái khác < 1 phút), cập nhật [../results.md](../results.md).
2. **Gemini run 2**: **chờ user báo**, rồi chạy lại generator sau **14:00 VN** (tự resume, tự dừng khi hết quota). Khi đủ 2 × 1000: chấm bằng `kaggle/eval_notebook.py --models gemini__gemini-3.5-flash-lite`, import, ghi sổ [kaggle-runs.md](kaggle-runs.md).
3. **Hỏi user**: vài lần đo lẻ trong lượt 2–3 có CPU host cao hơn thường (exp4 one_nosat/one_sat r2 22/26 %, exp1 seq_sat r2 35 %, exp1_tls mqtt r3 21 %, exp1_tls_ctrl h2 r3 25 %), có chuyển vào trial và chạy lại như Exp2 r1–r2 không. Bảng CPU: tính trung bình `host_cpu_pct` trong `host_samples.csv` của mỗi lần đo.
4. KS Table 2 và lỗi `clean_output`: **đã chốt** (decisions 2026-10-23), không cần làm gì.
5. Fig. 6 đã có (`results/official/exp3/v2/fig6.png`, trung bình các run; `python -m rcd.honeydata.plot`). Vẽ lại khi Gemini có điểm.
6. **Báo cáo chính thức** [../results.md](../results.md): bảng trung bình (ghi N, kèm trung vị cho ΔRTT), Fig. 4/5/6/8, Table 2.

## 3. Vấn đề mở / cần để ý

- **ΔTh Table 2**: nhiễu throughput giữa hai lần đối chứng ±10 % (ssh, h2), lớn hơn ngưỡng 2 % của bài; tỉ lệ đạt ΔTh dao động theo nhiễu này.
- **Bão hòa (Exp1/Exp4)**: ΔRTT ≤ 3 ms đạt 0 %, nhưng nhiễu đối chứng cũng 38–80 ms; bài báo cáo tương tự (latency tăng do bão hòa, không do redirect).
- **Snort MIGRATE alert lặp sau gói 100:** controller bỏ qua nhờ `on_repeat_alert: ignore` và `migrate_tried`.
- **Ngân sách Kaggle** lấy từ tốc độ đo, lưu ở `DOCS_PER_MIN` / `SETUP_MIN` (`kaggle/gen_batch_notebook.py`) và `BUDGET_MIN` (`kaggle/eval_notebook.py`).
