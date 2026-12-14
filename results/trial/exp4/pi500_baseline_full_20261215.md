# Exp4 trial — envelope Pi 500 MHz, baseline và Full, 10 khối — 2026-12-15

Trial, không vào N official. Chọn 500 MHz (≈ Pi 4 1,5 GHz) vì sát Fig. 8 hơn ở
RTT sat và CPU normal so với 600 MHz ([so sánh hai mức](pi_locked_20261214.md)).
Khóa như cohort 14/12: Ryu+Snort chung `rcd-pi.slice` CPU2–5 trần 500 MHz/4 GiB,
không quota; lab CPU6–7; `user.slice` 50% một CPU; guard xung, policy, cgroup,
nhiệt, tải nền. Mỗi khối chạy baseline và Full, đảo thứ tự arm và tải theo khối.
Pilot chọn 240 ICMP request/s: 220/s đạt CPU 87,5%, dưới ngưỡng 90%
([pilot](pi500_locked_pilot_20261215_013543/rounds.csv)). Hai arm cùng tải.

| Mean ± SD, N=10 | Baseline normal | Baseline sat | Full normal | Full sat | Bài Fig. 8 |
|---|---:|---:|---:|---:|---|
| RTT trung bình, ms | 161,91 ± 0,08 | 171,51 ± 1,65 | 157,51 ± 0,07 | 157,23 ± 0,06 | ~150 / >500 |
| RTT p99, ms | 168,67 ± 0,12 | 195,87 ± 5,30 | 160,67 ± 1,51 | 159,48 ± 1,05 | |
| Lệch RTT quanh gói 100, ms | 7,98 ± 0,23 | 35,76 ± 6,00 | 6,76 ± 0,63 | 6,68 ± 0,65 | |
| CPU Ryu, % một core | 7,61 ± 0,05 | 96,65 ± 1,43 | 4,71 ± 0,05 | 4,77 ± 0,06 | ~20 / >90 |
| CPU envelope, % 4 CPU | 1,94 ± 0,01 | 24,20 ± 0,36 | 1,23 ± 0,01 | 2,01 ± 0,06 | |
| RSS Ryu, MiB | 55,00 ± 0,00 | 55,24 ± 0,05 | 50,10 ± 0,00 | 50,10 ± 0,00 | |
| RAM envelope, MiB | 125,92 ± 6,43 | 126,22 ± 6,30 | 121,20 ± 6,52 | 121,72 ± 5,99 | ~1300 / >2800 |
| Anon envelope, MiB | 68,02 ± 0,01 | 68,31 ± 0,04 | 63,30 ± 0,00 | 63,32 ± 0,00 | |
| Đủ 120 reply / alert gói 100 / chuyển tuyến / không RST | 10/10 | 10/10 | 10/10 | 10/10 | |

40/40 lượt hợp lệ, 0 lượt loại, DAQ drop 0, xung tối đa 500.025 kHz,
host policy khớp sau restore. Full nhận đủ 240 ICMP request/s nhưng
`icmp_flow_cache: true` cài flow ICMP chính xác sau gói đầu, vẫn mirror cho IDS,
nên controller không bão hòa ở tải này; đây là hiệu quả cải tiến, không phải
mất tải. RAM envelope gồm page cache nên SD lớn hơn anon.

[Cohort](pi500_locked_pairs_20261215_014059/rounds.csv),
[log](../../logs/exp4/pi-campaign-20261215_013543.log). Lệnh:
`MHZS=500 PAIRS=10 ARMS="baseline full" bash experiments/exp4/pi_campaign.sh`.
Cohort hỏng `pi500_locked_pairs_20261215_013105` dừng sau 3 lượt vì tên thư mục
`_full` không hợp analyzer; đã sửa sang thư mục con theo arm, không import.

Giới hạn như cohort 14/12: N=10; 4 CPU logic = 2 core vật lý; cache/DRAM Intel;
tỷ lệ xung là ước lượng; RAM không có OS. RTT sat baseline chưa tới >500 ms
vì luật pilot dừng ở mức thấp nhất đạt ≥90% CPU.
