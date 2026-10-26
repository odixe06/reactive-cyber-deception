# ICMP: process CPU và nguồn phát — 2026-10-26

Đã chạy đủ9lượt; giữtrial, chưa chọn official. Ba nhánh ×3 lượt, thứ tự xoay; cùng image,
120 TCP request, 10 nguồn ICMP, khoảng phát cấu hình5ms, controller quota0.30core/
period10ms/4GiB. Control không cache; cache_ping giữ nguồn ping; cache_hping đổi
sang hping3 open-loop. Cache học exactflow/idle30s/mirrorIDS là kỹ thuật ngoài
bài, như trial reactive_icmp_cache trước. Đổi nguồn phát cũng ngoài bài; mục tiêu
phân biệt chi phí generator/OVS, không đổi mức tải để khớp CPU tác giả.

Hping payload56B được ghi rõ (mặc định cũ hping0B, ping56B). Khoảng phát cấu hình
không bảo đảm rate thực giống nhau; phải so packet counters/PCAP trước kết luận.
Control known ICMP không mirror, cache có mirror: không gọi đây là so cùng IDSload.
Process samples đọc /proc PID/starttime user/systemticks mỗi0.5s; cgroup đo riêng.
Process chết giữa mẫu có thể thiếu CPU cuối; kernel softirq không tự quy cho PID.
Giữ mọi lượt kể cả lỗi chức năng; không bỏ control khó đạt.

Chạy: PYTHONPATH=. systemd-inhibit --what=sleep --mode=block --why='RCD ICMP' /home/odixe/Tools/miniconda3/envs/rcd/bin/python scripts/isolated_trial.py --out results/trial/exp4/icmp_process_profile_20261026/session -- /home/odixe/Tools/miniconda3/envs/rcd/bin/python scripts/run_icmp_process_profile_20261026.py

Lỗi setup đầu: thiếu PYTHONPATH gây ModuleNotFoundError trước khi chạy mạng;
log giữ ở import_setup_failure. Chạy lại với PYTHONPATH=.; không tính lượt đo.

## Kết quả hoàn tất — 22:55 UTC+7

Đủ9lượt exit0, clock_ok=true/0clockstep. Exit0 không đồng nghĩa đạt chức năng.

| Nhánh, N=3 | CPUlab, %mộtcore | CPU nguồn phát | Echo/s ở collector,20s steady | RTTmean,ms | Đủ120reply/redirect101 |
|---|---:|---:|---:|---:|---:|
| Control ping, khôngcache |16.882|4.39|không mirror, không có mẫu tương đương|5649.8 ở4reply duy nhất r1; r2/r3 khôngreply|0/3|
| Cache+ping |527.151|514.75|2000.00|151.7375|3/3|
| Cache+hping3 |15.661|10.83|1968.20|153.9587|3/3|

Cache+hping giảm CPUlab97.03% so cache+ping, nhưng rate thấp1.59%; không gọi
same achievedrate tuyệt đối. IP length84B cả hai; nội dung/ICMPtiming/scheduler
không bảo đảm giống. CPU toàn host analyzer ghép packet:66.55→7.85%; đây không
phải cùng scope với cgroup full-run. Mean CPUcgroup controller1.659→3.156%,
IDS0.877→3.411%; cả hai tăng dù lab giảm. Không che tradeoff.

Mọi cache run:0loss/0RST/0serverretrans, alert100/cut101, IP/MAC/TTL/header giữ.
ΔRTTattack ping2.927/14.451/1.877ms vs hping14.355/5.084/5.858ms: không cải thiện
jitter đồng đều. Ngưỡng3ms này là diagnostic khi sat, không acceptance paper.
Control mất116/120/120request, khôngredirect; raw/analyzer giữ đủ thấtbại,
không lấy mean của4reply r1 đại diện toànnhánh. N nhỏ/scope khác Pi, **giữtrial**.

### Nguyên nhân và bài học

**Xác minh:** CPU trước đây bị quy chung cho lab chủ yếu đến từ processping,
không phải ovs-vswitchd trong cohort này. PIDCPU phân bổ chỉdelta sống giữa mẫu,
nhưng tổngping~515% giải thích phần lớn lab~527%. Đổi generator là canthiệp
kèm rate lệch1.59% và khác timing nên chưa tách tất cả cơ chế.

**Hỗ trợ cơ chế, chưa profiling callstack:** runtimeping iputils20211215,
CLK_TCK100. [Upstream đúng tag](https://github.com/iputils/iputils/blob/20211215/ping/ping_common.c)
main_loop có nhánh timeout ngắn, không cònpacketinflight thì recvmsgnonblocking/
sched_yield spinning. RTTICMP thấp saucache +interval5ms phù hợp nhánh này;
chưa trace nhánh thực tế, không gọi bằng chứng callstack.

**Thử thành công:** giảm mạnh chi phí bộ phát mà vẫn gần nominalrate/giữTCP.
**Chưa đạt:** jitter không cải thiện; không biết DAQdrop, PCAPcollector không
thay số Snortprocessed. Không dùng phươngán này để claim tái lập CPU/RAM Pi.
Lần sau kiểm pacing distribution/fixed sleep sender +rate match thực, đo normal
và no-redirect cùng nguồn trước kết luận jitter do migration.

Source chạy được giữ trong source/. Trong lúc r1control đang chạy, bổ sung
payload56B mặc định tạm cho hping; không ảnhhưởngping. Cả3hping meta xácnhận56B.
Sau khi hping r3 hoàn tất, restoredefault0B để không đổi các thử nghiệm floodcũ;
runner tái lập inject --sat-payload56 rõràng. Source cuối xem scripts/ và Git;
source_manifest là snapshot thờiđiểm đãghi, không âmthầm thay raw.
