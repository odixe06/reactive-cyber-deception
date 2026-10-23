# Bàn giao cho round tiếp theo

Cập nhật **2026-10-24 ~01:36 (UTC+7), checkpoint trước push GitHub**. Round sau làm theo thứ tự dưới đây; mỗi bước có điều kiện xong. Lệnh: [restart.md](restart.md). Nhật ký các phiên: [session-log.md](session-log.md).

Quy tắc vận hành (chi tiết [../decisions.md](../decisions.md)):
- Kernel Kaggle phải tự dừng (cell `GUARD`, skill `kaggle-notebook`).
- Máy local RAM ~10 GB: việc nặng chạy **tuần tự**. Campaign chạy **một mình**: không phân tích, vẽ, đọc file lớn hay watcher song song (tải nền làm hỏng số đo, findings Exp2). Poll Kaggle bằng tay.
- User đã cho chạy lại 5 phép đo rồi tiếp tục campaign mạng (2026-10-24); **Gemini vẫn dừng**. Chưa chạy campaign do probe đồng hồ trượt; xem bước 1 bên dưới.
- Kết quả chính thức chỉ nằm trong `results/official/`; mọi lần chạy thử hoặc sai kỹ thuật vào `results/trial/<thí nghiệm>/<đợt>/` và thêm một dòng vào [results/trial/README.md](../../results/trial/README.md).

## 0. Việc tay của user sau khi bật máy

- Clocksource vẫn `hyperv_clocksource_tsc_page`. Lỗi đồng hồ đã kiểm bằng A–B–A; sau dừng NTP và chờ 60 s, probe 120 s đạt ([../findings.md](../findings.md)).
- User **đã cho phép** dừng NTP suốt phiên đo, tự bật lại khi dừng/lỗi. Phiên dùng service tạm `rcd-network-campaign-20261024`: `ExecStartPre` dừng NTP, `ExecStopPost` bật lại; không đổi auto-start. Không có bước tay đang chờ.
- Pipeline Drive dự án khác giữ nguyên. Không pin CPU hay đổi quota/tham số workload. Chỉ kết luận trên CPU/probe thực tế, chưa chứng minh cô lập hoàn toàn khi có task nền.
- Nếu `docker ps` báo permission denied: `sudo setfacl -m u:odixe:rw /var/run/docker.sock`.
- Không có kernel Kaggle nào đang chạy.

## 1. Trạng thái lúc dừng

| Việc | Ở đâu | Trạng thái |
|---|---|---|
| Campaign mạng (`rcd.netexp.campaign --reps 100 --tls`) | `results/official/exp{1,1_tls,1_tls_ctrl,2,4}` | **Tạm dừng để commit/push theo user**. Đã khởi động sau khi thay 5 lượt; dừng đúng lúc bắt đầu `two_nosat_r6`, lượt đó giữ trong trial và phải chạy lại. Sau push tiếp tục qua helper/service `rcd-network-campaign-20261024`. Log `results/logs/campaign_session_20261024.log`; lúc khởi động chờ 60 s + probe 120 s rồi mới đo. Dừng an toàn: `touch results/campaign.stop`, NTP tự bật lại. Đủ **5 lượt** mọi cấu hình (Exp2 r1–r2 đã chạy lại 20:5x), cộng `exp1 one_nosat{,_hscut}_r6`. Các lần đo khác của lượt 6 (16:35–16:54, bị tải nền) đã chuyển vào `results/trial/*/host_load/`; chạy lại lệnh thì campaign tự bổ sung lượt 6. Một lượt ~27 phút |
| Phân tích mạng | `results/official/exp*/{rounds,aggregate}.csv`, log `results/logs/analyze_*.log` | chạy lại 4 analyzer tuần tự sau 5 lượt thay ngày 2026-10-24; snapshot/SD/tỉ lệ đạt ở [../results.md](../results.md). Không phân tích khi campaign đang đo |
| Gemini generator | máy local | **dừng theo yêu cầu user** (2026-10-23 16:4x); chỉ chạy lại khi user báo |
| Exp3 v2 sinh | `results/official/exp3/v2/run{1,2}/generations/` | Llama-3, gpt-oss, Faker xong 2 × 1000. Gemini run 1: đủ 1000 (doc lỗi d0508 đã chạy bù lúc 16:35, file 1001 dòng: dòng lỗi cũ vẫn còn; `eval_notebook.py` assert 1000 dòng → bỏ dòng lỗi trước khi chấm). Gemini run 2: **500/1000**, quota ngày hết |
| Exp3 v2 chấm | `summary.json` + `metrics/` | Faker, Llama-3, gpt-oss xong |

Ghi chú: job Gemini hẹn 14:02 dùng đường dẫn cũ `results/exp3/`, sinh 500 tài liệu cho run 2 ở đó; đã chuyển vào `results/official/exp3/v2/run2/` (ghi trong `results/official/exp3/v2/logs/gemini.log`). Lệnh trong [restart.md](restart.md) đã đúng đường dẫn mới.

## 2. Việc tiếp theo (theo thứ tự)

1. **Sau khi push GitHub thành công, tiếp campaign** bằng helper local ([restart.md](restart.md)); quyền chạy tiếp đã có. Hiện service đã dừng, NTP active. Lượt `two_nosat_r6` bị ngắt để làm checkpoint đã chuyển `results/trial/exp1/interrupted_for_git_20261024/`, helper sẽ chạy lại. Không khởi động bản thứ hai nếu service đã active.
   - Kiểm `systemctl status rcd-network-campaign-20261024 --no-pager`, log `results/logs/campaign_session_20261024.log`.
   - **Xong khi** đạt 100 lượt/cấu hình hoặc user yêu cầu dừng; mỗi phiên bật máy tiếp theo resume qua helper sau kiểm clocksource. `touch results/campaign.stop` dừng sau lượt đang chạy, tự bật NTP lại.
   - Trước mỗi phiên: NTP dừng, chờ 60 s, probe 120 s. Probe suốt từng lượt; lỗi đồng hồ → lượt đó vào `results/trial/<exp>/clock_instability_20261024/`, service dừng và NTP bật lại. Nếu service lỗi, đọc log trước khi thử lại; thêm dòng trial README nếu có lượt bị cách ly.
   - Campaign chạy một mình trong phạm vi dự án: không analyzer/vẽ/watcher song song. Mỗi khi dừng mới chạy 4 analyzer tuần tự, cập nhật số liệu/N trong [../results.md](../results.md).
   - **5 phép đo đã chạy thay và audit xong**; không lặp lại lô này. Sổ kiểm: `results/logs/measurement_20261024/{rerun_manifest,rerun_audit,rerun_conditions}.json`, `rerun_comparison.csv`; bản gốc ở trial như bước 3.
2. **Gemini run 2**: **chờ user báo**, rồi chạy lại generator sau **14:00 VN** (tự resume, tự dừng khi hết quota). Khi đủ 2 × 1000: chấm bằng `kaggle/eval_notebook.py --models gemini__gemini-3.5-flash-lite`, import, ghi sổ [kaggle-runs.md](kaggle-runs.md).
3. **5 lượt đã thay thành công**: CPU host cũ → mới: Exp4 `one_nosat_r2` 22.09 → 3.09 %, `one_sat_r2` 25.76 → 5.95 %; Exp1 `seq_sat_r2` 35.18 → 15.35 %; TLS `mqtt_r3` 21.01 → 4.24 %; TLS control `h2_r3` 24.60 → 4.05 %. Probe từng lượt đạt, 97 file gốc xác minh SHA-256. Số đo/giới hạn kết luận ở [../results.md](../results.md), không chép thành báo cáo kết quả cuối của campaign.
4. KS Table 2 và lỗi `clean_output`: **đã chốt** (decisions 2026-10-23), không cần làm gì.
5. Fig. 6 đã có (`results/official/exp3/v2/fig6.png`, trung bình các run; `python -m rcd.honeydata.plot`). Vẽ lại khi Gemini có điểm.
6. **Báo cáo chính thức** [../results.md](../results.md): bảng trung bình (ghi N, kèm trung vị cho ΔRTT), Fig. 4/5/6/8, Table 2.

## 3. Vấn đề mở / cần để ý

- **ΔTh Table 2**: nhiễu throughput giữa hai lần đối chứng ±10 % (ssh, h2), lớn hơn ngưỡng 2 % của bài; tỉ lệ đạt ΔTh dao động theo nhiễu này.
- **Bão hòa (Exp1/Exp4)**: ΔRTT ≤ 3 ms đạt 0 %, nhưng nhiễu đối chứng cũng 38–80 ms; bài báo cáo tương tự (latency tăng do bão hòa, không do redirect).
- **Snort MIGRATE alert lặp sau gói 100:** controller bỏ qua nhờ `on_repeat_alert: ignore` và `migrate_tried`.
- **Ngân sách Kaggle** lấy từ tốc độ đo, lưu ở `DOCS_PER_MIN` / `SETUP_MIN` (`kaggle/gen_batch_notebook.py`) và `BUDGET_MIN` (`kaggle/eval_notebook.py`).
