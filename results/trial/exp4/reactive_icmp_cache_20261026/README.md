# Exp4: reactive ICMP flow cache + IDS mirror

Trial mới, chưa chạy/kết luận. Phát triển từ proactiveICMP trial: tránh biết sẵn
saturatorport/IP từ lab. Chỉ thay controllerconfig `icmp_flow_cache:true`;
controllerimage mới giống nhau ở control/treatment, defaultfalse giữ baseline.

**Kỹ thuật ngoài bài:** sau khi học MAC/in_port và có IPv4/ICMP với một đầu
protected, Ryu cài exactflow (inport,eth_dst,srcIP,dstIP,protoICMP), priority50,
idle30s. Chỉ cài khi đích L2 đã biết một port thường; unknown/flood vẫncontroller.
Mỗi direction học riêng, mọi gói mirrorIDS. Honey/IDS ingress giữ guard cũ;
TCP không match, vẫn qua IDS/controller/translator, alert100/cut101 như trước.
Không phải cacheTCP sautranslate; không quảng cáo có xử lý attackICMP mới
(trước đây ruleSnort chỉTCP). Không biết trước các IP/port saturator trongcontroller.

3cặp xen kẽ vớicontrol,120TCPpacket/10ICMPhost/nominalinterval5ms,
controller0.30core/4GiB. Actualpingrate có thể khác nominal, báo cả tx/rx/loss.
ScopeMonitor thêm giống cảhai nhánh: controller/IDS/lab cgroupcpu/memory/throttle,
để phân biệt giảmCPUcontroller với chuyển chi phí raIDS/lab/testgenerator.
Không cộng lab chứaattacker thành PiController. Kiểmflowcounter/PCAP mirror,
client/fullcriteria, costRAM/CPU, alert/cut trước chọn official riêng.

```bash
docker compose build controller
PYTHONPATH=. python scripts/isolated_trial.py --out results/trial/exp4/reactive_icmp_cache_20261026/session -- python scripts/run_reactive_icmp_cache_trial_20261026.py
```

Giả thuyết: cache20flowICMP thay xử lý perpacket giảm queue và giúp TCP hoạt
động dưới tải. Khác proactive ở thời điểm học/thiếu topologyoracle; chưa có
kết quả thì chưa gọi tối ưu thành công. Xem scope/counters để tìm nguyên nhân
hostCPU tăng trong trialproactive trước, không mặc định mọi tài nguyên đều giảm.

## Dừng theo yêu cầu user

**CHƯA CHẠY.** Prototype đã lưu implementation.patch/controller_config.yaml;
đã gỡ khỏi source controller để không trộn code chưa kiểm vào kết quả. Helper
từ chối chạy nếu chưa cài config. Khi user cho tiếp, review/apply patch, copy
config tới controller/config/exp1_icmp_cache.yaml, build controller rồi mới
chạy lệnh trên. Không có kết quả hoặc claim cải thiện cho phương án này.
