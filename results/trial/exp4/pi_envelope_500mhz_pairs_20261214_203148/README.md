# Exp4 trial — envelope Pi 500 MHz, 3 cặp — 2026-12-14

Trial, không vào N official. Ryu và Snort chung `rcd.slice/rcd-pi.slice`:
CPU2–5 trần 500 MHz, 4 GiB, không swap, không CFS quota. Lab CPU6–7 ở 3,6 GHz.
Python microbench trên CPU2: 500 MHz chậm 7,3× so 3,6 GHz (tỷ lệ 0,137),
gần tỷ lệ Geekbench Pi 4 1,5 GHz / Intel quy về 3,6 GHz (~0,136).
Tải 220 ICMP request/s chọn bằng luật pilot cũ (thấp nhất có CPU Ryu ≥90%
một core và đủ chức năng): [pilot](../pi_envelope_500mhz_pilot_20261214_202900/selection.json).

| Phép đo (trung bình ± SD, N=3) | Normal | Saturated | Bài Fig. 8 |
|---|---:|---:|---|
| RTT trung bình, ms | 161,92 ± 0,07 | 176,97 ± 4,78 | ~150 / >500 |
| CPU Ryu, % một core 500 MHz | 7,51 ± 0,03 | 91,39 ± 3,69 | ~20 / >90 |
| CPU envelope, % 4 CPU | 1,95 ± 0,01 | 22,88 ± 0,92 | |
| RSS Ryu, MiB | 55,00 ± 0,00 | 55,27 ± 0,06 | |
| RAM envelope (memory.current), MiB | 110,31 ± 0,44 | 110,42 ± 0,50 | ~1300 / >2800 |
| Đủ 120 reply / alert gói 100 / chuyển tuyến | 3/3 / 3/3 / 3/3 | 3/3 / 3/3 / 3/3 | |

Không lượt nào bị guard loại; DAQ drop 0. Pilot dải rộng:
[20–48](../pi_envelope_500mhz_pilot_20261214_200739/rounds.csv),
[100–400](../pi_envelope_500mhz_pilot_20261214_201921/rounds.csv).
300 req/s: CPU 100%, RTT 804 ms, không alert vì Listing 1 đòi 100 gói trong 60 s.
Runner [pi_profile.py](../../../../experiments/exp4/pi_profile.py), host [pi_host.sh](../../../../experiments/exp4/pi_host.sh).
