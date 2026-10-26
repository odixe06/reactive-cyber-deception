# Exp4: ICMP background forwarding trong OVS, giữ IDS mirror

Trial mới, chưa có kết luận. N=3 cặp xen kẽ, cùng120TCPpacket,10ICMP hosts,
controller0.30core/4GiB, netem150ms. Không đổi code/controller TCP redirection.

**Kỹ thuật ngoài bài:** lab cài hai OpenFlow rule/ICMP host, match IP/ICMP,
in_port và đích/source cụ thể: request→victim, response→host. Actions vẫn
mirror IDS port4. TCP attacker không match, vẫn qua Ryu/IDS và translator.
Giảm packet_in cho traffic stateless đã có policy; không loại Snort quan sát.
Đây là proactive ICMP forwarding thay table-miss từng gói của baseline tác giả.

**Thiết kế tải thêm ngoài bài:** cả control/treatment dùng ping interval5ms,
10hosts (nominal2000echo/s), thay flood closed-loop preload25. Nhằm so cùng
offered rate thay việc treatment tự gửi nhanh hơn khi RTT giảm. Thực tế ping
có thể lệch lịch; phải báo transmitted/received/time thực. Không gộp baseline
closed-loop cũ. IDS baseline vốn chỉ có TCP mirror; treatment thêm cả ICMP.

Giả thuyết: giảm controller queue/CPU/latency nhưng vẫn alert100/cut101,
khôngloss/RST/IP/MAC/TTL/size đổi. Đo RTT, CPU/RAM scope riêng, packet_in/s,
flow counters IDS mirror và ping rate; không ép CPU/RAM khớp số Pi của bài.
N3 chỉ là scouting; chưa chứng minh Pi thật hoặc hoàn tất campaign100.

```bash
PYTHONPATH=. python scripts/isolated_trial.py --out results/trial/exp4/icmp_offload_20261026/session -- python scripts/run_icmp_offload_trial_20261026.py
```

Kết quả/nhận xét/bài học sẽ thêm sau phân tích; lỗi giữ nguyên trong trial.

## Kết quả / quyết định khi dừng

3cặp hoàn tất, clock_ok=true, không lọc lượt. Control3/3 không mở được TCP:
0/120reply, không alert/handover. Treatment3/3 đạt alert100/cut101, không
loss/RST/retrans và giữIP/MAC/TTL/header; RTT151.711±0.029ms,
ΔRTTattack1.188±0.149ms, handover0.672±0.046ms.
ControllerCPU4.005±0.242% **quota0.30core**, RSS50MiB; CPUtoàn host~63.92%.
Nominal2000echo/s; treatment ví dụ~199.9echo/s/host, controlr1~79.3/host
và mấtICMP62%. Không giả định achievedofferedrate giống nhau chỉ vì cùng -i.
Flowcounters chứng minh cảhai chiều output tớiIDS4; còn thiếu auditDAQdrop/
per-role costs, không tuyên bố giảm tài nguyên toàn hệ thống.

**Giữtrial:** cải thiện chức năng rõ trong tải này nhưng chi phí host/IDS chưa
được tách, N3/cgroup không tương đương Pi thật. BaselinefailedRTT=NaN, không
đặt0ms hoặc tính phầntrăm giảmRTT từNaN. Analyzer connectionfailure/loss đã sửa,
3regression đỏ trước sửa, xanh sau sửa; lưu log ở trial. Bài học: kiểm full
coverage/cut trước mean, tách tài nguyên controller khỏi host/testgenerator.
