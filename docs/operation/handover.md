# Bàn giao cho round tiếp theo

Viết lúc dừng phiên **2026-10-23 ~15:40**. Round sau làm theo thứ tự dưới đây; mỗi bước có điều kiện xong. Lệnh: [restart.md](restart.md). Nhật ký các phiên: [session-log.md](session-log.md).

Quy tắc vận hành (chi tiết [../decisions.md](../decisions.md)):
- Kernel Kaggle phải tự dừng (cell `GUARD`, skill `kaggle-notebook`).
- Máy local RAM ~10 GB: việc nặng chạy **tuần tự**. Campaign chạy một mình, không kèm watcher hay phân tích nền; poll Kaggle bằng tay.
- Kết quả chính thức chỉ nằm trong `results/official/`; mọi lần chạy thử hoặc sai kỹ thuật vào `results/trial/<thí nghiệm>/<đợt>/` và thêm một dòng vào [results/trial/README.md](../../results/trial/README.md).

## 0. Việc tay của user sau khi bật máy

- **Đặt lại clocksource** sau mỗi lần khởi động WSL, **trước khi chạy campaign** (lệnh ở [restart.md](restart.md)). Kiểm: `cat /sys/devices/system/clocksource/clocksource0/current_clocksource` phải ra `hyperv_clocksource_tsc_page`. Nếu còn `tsc`, đồng hồ nhảy +2–4 s mỗi ~35 s và số đo mạng hỏng.
- Nếu `docker ps` báo permission denied: `sudo setfacl -m u:odixe:rw /var/run/docker.sock`.
- Không có kernel Kaggle nào đang chạy.

## 1. Trạng thái lúc dừng

| Việc | Ở đâu | Trạng thái |
|---|---|---|
| Campaign mạng (`rcd.netexp.campaign --reps 100 --tls`) | `results/official/exp{1,1_tls,1_tls_ctrl,2,4}` | **Dừng** bằng file stop lúc 15:20: đủ **5 lượt** (chạy từ 13:03, sau khi sửa đồng hồ), cộng `exp1 one_nosat_r6`. Chạy lại lệnh thì tự bổ sung từ `rep 6 exp1 two_nosat`. Một lượt ~27 phút (có VM + đối chứng) |
| Phân tích mạng | `results/official/exp*/{rounds,aggregate}.csv`, log `results/logs/analyze_*.log` | chạy lúc 15:2x trên 5 lượt; số tạm ở [../results.md](../results.md) |
| Gemini generator | máy local | **dừng theo yêu cầu user** (2026-10-23 16:4x); chỉ chạy lại khi user báo |
| Exp3 v2 sinh | `results/official/exp3/v2/run{1,2}/generations/` | Llama-3, gpt-oss, Faker xong 2 × 1000. Gemini run 1: đủ 1000 (doc lỗi d0508 đã chạy bù lúc 16:35, file 1001 dòng: dòng lỗi cũ vẫn còn; `eval_notebook.py` assert 1000 dòng → bỏ dòng lỗi trước khi chấm). Gemini run 2: **500/1000**, quota ngày hết |
| Exp3 v2 chấm | `summary.json` + `metrics/` | Faker, Llama-3, gpt-oss xong |

Ghi chú: job Gemini hẹn 14:02 dùng đường dẫn cũ `results/exp3/`, sinh 500 tài liệu cho run 2 ở đó; đã chuyển vào `results/official/exp3/v2/run2/` (ghi trong `results/official/exp3/v2/logs/gemini.log`). Lệnh trong [restart.md](restart.md) đã đúng đường dẫn mới.

## 2. Việc tiếp theo (theo thứ tự)

1. **Campaign tiếp** (nền, `setsid`, lệnh ở [restart.md](restart.md)), sau khi đặt clocksource.
   - **Xong khi** đạt số lượt user chấp nhận (đích 100; ~2.2 lượt/giờ).
   - Mỗi khi dừng: chạy 4 analyzer tuần tự (Table 2 ~50 s, các cái khác < 1 phút), cập nhật [../results.md](../results.md).
2. **Gemini run 2**: **chờ user báo**, rồi chạy lại generator sau **14:00 VN** (tự resume, tự dừng khi hết quota). Khi đủ 2 × 1000: chấm bằng `kaggle/eval_notebook.py --models gemini__gemini-3.5-flash-lite`, import, ghi sổ [kaggle-runs.md](kaggle-runs.md).
3. **Chốt cách gộp KS p cho Table 2** (hỏi user). KS giữa hai lần đối chứng với luồng bulk (ssh, h2) cũng trượt (trial `t2_clean`), nên tiêu chí "KS p > 0.10" của bài không đo được sự khác biệt do redirect. Phương án: so redirect-vs-control với control-vs-control (đối chứng thứ hai), hoặc chỉ báo KS cho mqtt. Ghi kết quả vào deviations N14.
4. **Exp2 lượt 1–2 bị tải nền** (KPI#2 14.5 / 11.8 s, xem [../findings.md](../findings.md)): **hỏi user** giữ, hay chuyển sang trial rồi chạy lại.
5. **Lỗi phụ `clean_output`** (Llama-3 còn dòng `<document>` ở ~34 % output, [../findings.md](../findings.md)): **hỏi user** có sửa, làm sạch lại từ `raw` và chấm lại (Kaggle ~20 phút) không.
6. Fig. 6 đã có (`results/official/exp3/v2/fig6.png`, trung bình các run; `python -m rcd.honeydata.plot`). Vẽ lại khi Gemini có điểm.
7. **Báo cáo chính thức** [../results.md](../results.md): bảng trung bình (ghi N, kèm trung vị cho ΔRTT), Fig. 4/5/6/8, Table 2.

## 3. Vấn đề mở / cần để ý

- **ΔTh Table 2**: nhiễu throughput giữa hai lần đối chứng ±10 % (ssh, h2), lớn hơn ngưỡng 2 % của bài; tỉ lệ đạt ΔTh dao động theo nhiễu này.
- **Bão hòa (Exp1/Exp4)**: ΔRTT ≤ 3 ms đạt 0 %, nhưng nhiễu đối chứng cũng 38–80 ms; bài báo cáo tương tự (latency tăng do bão hòa, không do redirect).
- **Snort MIGRATE alert lặp sau gói 100:** controller bỏ qua nhờ `on_repeat_alert: ignore` và `migrate_tried`.
- **Ngân sách Kaggle** lấy từ tốc độ đo, lưu ở `DOCS_PER_MIN` / `SETUP_MIN` (`kaggle/gen_batch_notebook.py`) và `BUDGET_MIN` (`kaggle/eval_notebook.py`).
