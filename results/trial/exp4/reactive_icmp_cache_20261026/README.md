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

Ba nhánh control/proactive/reactive, ba lượt/nhánh, thứ tự xoay C-P-R/P-R-C/R-C-P;120TCPpacket/10ICMPhost/nominalinterval5ms,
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

## Tiếp prototype trong phiên mới

Patch đãreview/apply, configcài, controllerimagebuildthànhcông. Tất cả ba nhánh
chạy cùng image; flag mặcđịnhfalse. Manifest `experiment.json` khóa thứ tự,
cấu hình và codehash trước đo. Nhánh proactive dùng cơ chế cũ với topologybiết
trước; so reactive/proactive để kiểm chi phí học flow động.

Baseline mặc định không mirror ICMP đã biết đích; hai nhánh offload có mirror.
Vì thế không gọi baseline→offload là chỉ đổi xử lý với IDSload giống hệt.
Báo actualpingrate, packet_in, CPU mỗi role và dropcounter cùng chức năng TCP.
Snort `SIGUSR1` dumpstats chỉ sau workload, trước stop; không thêm signal vào
cửa sổ đo. [Tài liệu Snort §1.11](https://snort-org-site.s3.amazonaws.com/production/document_files/files/000/000/249/original/snort_manual.pdf).

Giữ trial đến khi có kết quả/kiểm chứng; prototype phiên trước chưa chạy không
được dùng làm bằng chứng. Không cộng lab chứa generator/attacker thành Pi.

## Kết quả ba nhánh, N=3 mỗi nhánh

Conditionsđạt, cả9runexit0/đủ120reply/alert100/cut101/noRST/retrans, giữIP/MAC/TTL/header.
BaselineRTT202.222ms, proactive151.987ms, reactive151.806ms. ReactiveΔattack
1.453ms, cả3≤3ms; proactive3.636ms,2/3≤3ms. Ngưỡng3ms trongsat làchẩn đoán,
không phải điều kiện paperExp4 riêng. Baselinephiên này cả3TCPhoạtđộng, không
suy baseline luônconnectfail từlô cũ.

Cgroup CPU theo **một corehost**, TB cácrun: controller baseline~17.96%,
proactive~0.77%, reactive~0.93%; lab~28.65%→538.88%/536.17% (labchứa
Mininet/victim/generator/OVSuserspace), IDS~0.27%→1.12%/1.07%. WholehostCPU
baseline15.22%→76.02%/74.29%. Nominalschedule giống nhau nhưng actualecho/s
~1098→2000/1996; workload đạtđược khác, không thể quy mọiCPU tăng cho cache.

PCAPcollectorproactive100936/101020/101108ICMP đúngcountercácOVSflowsmirror;
reactive100802/100668/100742ICMP, hơn flowcounter do các góiđầu quaPacketOut.
Chỉ chứngminh collector nhận traffic, **không chứngminh Snort khôngdrop**.
SignalUSR1 gửi được nhưng Snort-q khôngxuấtDAQstats; `daq_drop_known:false`.
Nguồn `resource_and_mirror_audit.json`, perroleCSV, OVSflows/ports/PCAP và IDSlogs.

**Giữtrial:** flowhọcđộng hoạtđộng, giảm queueRyu nhưng chưa giảm costtoànhost;
cần profiletừngprocesslab/nguồnICMP vàDAQ trước chọnofficial/Pi claim.
Không kếtluận CPUđãchuyển sangSnort: IDSCPU thấphơnlab rất nhiều.
