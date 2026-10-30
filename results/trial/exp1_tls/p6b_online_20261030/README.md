# P6b online — stealth monitor trong lượt Exp1 TLS, rollback khi báo động — 2026-10-30

Nhóm **đổi pipeline**. Tiếp theo [P6b offline](../stealth_monitor_20261030/README.md) (false alarm 1/12 leave-one-out,
jitter 5 µs phát hiện 12/12 ở frontend, redirect thật 2/6). Tiêu chí khóa trước (handover 30/10): power với positive
control ≥ offline; false alarm ≤ 1/12; đo độ trễ quyết định và chi phí rollback.

## Thiết kế

- `rcd/netexp/stealth_monitor.py` (stdlib, chạy trong `rcd-lab` không có numpy/scipy): cùng thống kê offline. KS hai
  mẫu p exact cho n=m=500 (công thức đường lattice, lệch scipy ≤2e-16, test `tests/test_stealth_monitor.py`); đọc
  stream pcap live từ `tcpdump -w -` trên `front-eth0`; r tính lại từ `front.pcap` cũ trùng offline.
- `lab/exp1_tls_proxy.py` (flag mặc định tắt): `--stealth-monitor <ngưỡng>`; `--monitor-action rollback` = CRIU
  dời backend honey→victim + `private_path(1)`; `--monitor-jitter-us J` (positive control phần mềm: cộng U(0,J) µs
  vào timestamp sau handover, như offline); `--inject-jitter-us J` (positive control vật lý: netem J±J µs trên
  link honey sau handover). Quyết định một lần, 20 s sau handover; lượt control dùng sự kiện placebo = gói dữ liệu
  client thứ 100 tại frontend (trigger của rule IDS) + 0.25 s.
- Ngưỡng 0.1525 = max r của 12 flow placebo frontend ở cohort 27/10 (`h2_loadcalibration_20261027`).

`PYTHONPATH=. $PY scripts/run_p6b_online_20261030.py`; chấm `scripts/score_p6b_online_20261030.py` → [score.json](score.json).
H2 45 s, FQ 52 Mbit/s, single segment, 16 stream (= control52 của calibration). 4 arm × 3 lặp, xoay; `smoke/` là lượt
thử sw5 trước cohort (báo động, rollback đạt).

## Kết quả

| Arm | r (3 lượt) | Báo động | Rollback | Client exit 0 / RST tại attacker |
|---|---|---|---|---|
| control (placebo) | 0.212 / 0.164 / 0.047 | **2/3** (false alarm) | — | 3/3 / 0 |
| redirect thật | 0.152 / 0.164 / 0.129 | 1/3 | 1/1 đạt, 0.155 s | 3/3 / 0 |
| redirect + jitter phần mềm 5 µs | 1.0 / 1.0 / 1.0 | **3/3** | 3/3 đạt, 0.16–0.18 s | 3/3 / 0 |
| redirect + netem 50±50 µs link honey | 0.135 / 0.064 / 0.206 | 1/3 | 1/1 đạt, 0.154 s | 3/3 / 0 |

- Quyết định ra 20.15–20.33 s sau handover (tính toán ≤0.33 s). Sau rollback victim nhận lại toàn bộ traffic
  (72–205 nghìn gói), honey 0 gói sau 1 s; client không lỗi, attacker không thấy RST.
- r online = r tính lại từ `front.pcap` ở 10/12 lượt; 2 lượt lệch ≤0.0012 (capture live và capture file lệch 1 cửa sổ).

## Kết luận

- **Cơ chế đạt**: giám sát live, quyết định, rollback CRIU an toàn trong ~0.16 s, positive control phần mềm 3/3.
- **Không đạt tiêu chí false alarm** (2/3 ≫ 1/12): ngưỡng hiệu chỉnh trên cohort khác không chuyển được sang phiên
  mới; phân bố r dưới null trôi theo phiên (nền không dừng, đúng như [phân tích KS](../../../../docs/analysis/ks-root-cause-20261030.md)).
- Redirect thật (0.13–0.16) và netem 50 µs trên link honey (0.06–0.21) nằm trong khoảng nhiễu của control
  (0.05–0.21): ở frontend, relay + FQ pacing hấp thụ biến thiên phía backend, nên thống kê không phân biệt được.
  Jitter phần mềm 5 µs bị bắt vì được cộng thẳng vào timestamp tại điểm đo, không đi qua pacing.
- Capture egress `front-eth0` đã nằm sau qdisc FQ, tức đúng chuỗi thời gian attacker nhận (cộng link). Việc 50 µs
  jitter phía backend không hiện ra ở đây là tin tốt cho stealth của kiến trúc frontend cố định: decoy chậm/rung hơn
  vẫn không lộ qua timing, chừng nào frontend còn backlog.
- Hệ quả: dùng P6b làm báo động trực tuyến kèm rollback sẽ **hủy deception do báo nhầm** (redirect r2 là ví dụ).
  Không chọn. Nếu tiếp tục: hiệu chỉnh ngưỡng trong chính phiên (placebo trước alert của cùng flow) và kiểm lại
  power với nhiễu vật lý lớn hơn hoặc khi frontend không backlog.

N=3/arm, một host, một giao thức (H2).
