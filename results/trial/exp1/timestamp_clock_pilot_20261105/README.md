# Pilot module đồng hồ TCP timestamp — trial

6run: full ứng viên/clock-corrected/control × paper/echo-ID, seq/nosat250 requests.
N=1 kiểm module và instrumentation; chưa chọn full/ablation cuối. Cùng seed,
CPU/RAM/image/rule/pacing đã khóa; flagts_wallclock là khác biệt phương pháp duy nhất.
DAQ script mount mới áp mọi nhánh; snapshot/manifest riêng, không trộn pilot cũ.
Mục tiêu: giảm residual clock so pre và no-redirect, không tạo sai reply/route
hoặc repeated seq/RTT regression. Module thất bại cũng giữ đầy đủ.
Runner: python -m experiments.exp1.run --stage timestamp_pilot --out results/trial/exp1/timestamp_clock_pilot_20261105

## Audit hoàn tất — N=1 mỗi cell

6/6 run,44 source snapshots đúng SHA256; recompute raw integrity khớp; image/
CPU/RAM đúng mọi run. Không exception, capture/IDS đủ protected requests,
DAQ counters6/6 known, drop0. verification.json.

| Workload | TS clock residual max phase ms: T+H+L | +clock | Control |
|---|---:|---:|---:|
| Paper seq/nosat | 1.529 | 1.061 | 0.957 |
| Echo-ID seq/nosat | 5.903 | 1.571 | 0.629 |

Mọi nhánh250/250reply đúng, backend đủ, execution trùng0, repeated sequence0,
fingerprint giữ, đúng2 redirect ở nhánh phản ứng. RTTp99 paper156.950→156.903ms,
echo157.223→157.227ms: chưa thấy thay đổi đáng kết luận; không tuyên bố tương
đương/không hồi quy từ một lần chạy. Clock step host max<0.035ms.

Ứng viên clock đủ điều kiện đưa vào **screening20 lượt/cell**, chưa chọn full.
Khóa endpoints/quy tắc trước screening trong experiments/exp1/screening_protocol.json.
Không gộp6 lượt này vào N screening hoặc official.
