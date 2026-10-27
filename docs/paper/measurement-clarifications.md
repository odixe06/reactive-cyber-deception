# Đối chiếu phép đo với PDF gốc — 2026-10-26

Nguồn chính: [PDF local](../../1-s2.0-S138912862600215X-main.pdf).
Số trang bên dưới là **số in cuối trang**, trùng thứ tự trang PDF. Đã đọc
§4.2.3, §4.3, §4.5 và xem ảnh Fig. 8; không dùng summary làm bằng chứng.
Nhãn: **Xác minh** = nguồn nói trực tiếp; **Suy luận** = cách diễn giải;
**Chưa biết** = nguồn chưa cung cấp đủ chi tiết.

## 1. KS: bài chốt gì, bỏ ngỏ gì?

**Xác minh — [§4.2.3, tr. 11](../../1-s2.0-S138912862600215X-main.pdf#page=11):**

- Ba flow riêng: SSH trong TLS qua stunnel, HTTP/2 qua nginx, MQTT liên tục.
  Snort kích hoạt MIGRATE khi qua packet 100; Ryu đổi OpenFlow sang honeypot.
  Tiêu đề gồm encrypted **và adaptive-window**, không nói MQTT bắt buộc TLS.
  Rebuild MQTT dùng mosquitto/Paho TCP1883 không TLS; không gọi nhánh này là MQTT/TLS.
- Đo từ phía Attacker: RTT, throughput, retransmissions; KS dùng
  **inter-packet intervals**, không nói dùng RTT cho KS.
- Cụm nguyên văn: “every 500 inter-packet intervals”; phép thử **two-sample
  Kolmogorov–Smirnov**, tính **p-value**. Kết quả được tổng hợp vào Table 2.
- Table 2 ghi p-value SSH/TLS **0.11**, HTTP/2 **0.14**, MQTT **0.18**.
  Đoạn kết quả nói mọi KS test có p-value trên **0.10**, so với mức ý nghĩa
  **0.05**. Không công bố KS statistic **D**.

**Chưa biết — §4.2.3 không đặc tả:**

| Chi tiết cần để tái lập | PDF cung cấp? |
|---|---|
| Hai mẫu chính xác là trước/sau redirect, hai cửa sổ liên tiếp, hay baseline riêng? | Không định nghĩa |
| 500 là kích thước mỗi mẫu, tổng hai mẫu, hay nhịp thực hiện test? | Không làm rõ ngoài cụm trên |
| Cửa sổ trượt hay rời; xử lý phần dư; loại khoảng chứa sự kiện redirect? | Không |
| Gói chiều nào; toàn bộ TCP hay payload; ACK/retransmission có tính không? | Không |
| Timestamp từ pcap hay client; độ phân giải; lọc outlier? | Không |
| Cách gộp nhiều p-value thành một ô Table 2: mean/min/median/khác? | Không |
| Số lần lặp, số test/cửa sổ mỗi flow, exact/asymptotic KS, hiệu chỉnh multiple testing? | Không |

**Suy luận:** so phân phối trước/sau là lựa chọn hợp mục tiêu phát hiện thay đổi
timing, nhưng chưa thể gọi là công thức tác giả công bố. Riêng mốc packet 100
không tự tạo đủ 500 khoảng trước redirect trong một flow bắt đầu đếm từ 1;
không thể tự điền phần thiếu bằng giả định. Phải tách **phương pháp công bố**
khỏi **quy ước rebuild** trước khi kết luận KS rebuild đúng/sai bài.

**Giới hạn diễn giải:** p cao cho biết phép thử chưa bác bỏ cùng phân phối ở
mức ý nghĩa chọn; không phải bằng chứng tuyệt đối Attacker không thể phát hiện.
PDF diễn giải mạnh hơn giới hạn thống kê này.

## 2. Exp2 không gọi LLM: đúng phạm vi bài

**Xác minh — [§4.3, tr. 11](../../1-s2.0-S138912862600215X-main.pdf#page=11):**
tác giả ghi nguyên văn “full system without LLM”. Exp2 ghép stealth redirection
với tạo honeypot theo yêu cầu bằng KVM. §4.3.1 nói giữ kiến trúc Fig. 3, thực
hiện copy on-demand khi IDS báo; §4.3.2 nói redirect chỉ sau instantiation.
[Discussion, tr. 13](../../1-s2.0-S138912862600215X-main.pdf#page=13) nhắc lại
integration Mininet/KVM **without LLM**. Honeydata sinh bởi LLM được đánh giá
riêng tại §4.4/Exp3, không phải chi phí bắt buộc của Exp2.

**Xác minh — code hiện tại:**

- [exp2_blocking.yaml](../../controller/config/exp2_blocking.yaml):
  `clone.enabled: true`, `clone.blocking: true`, `clone.honeydata: false`.
- [app.py, request_clone](../../controller/rcd_controller/app.py#L475):
  gửi `honeydata = c.get("honeydata", True) and pillar in ("C", "I")`;
  config false giữ request false dù MIGRATE ánh xạ sang C. Không gửi `files`.
- [clone_manager.py, clone](../../lab/clone_manager.py#L136):
  `not req.honeydata` chọn `(req.files, {})`, bỏ qua `fetch_honeydata`.
  Request trên không có `files`, nên `boot(..., files=None)`; nhánh tạo ISO
  ở [boot](../../lab/clone_manager.py#L81) cũng không chạy.

**Kết luận phạm vi:** Exp2 này bỏ gọi LLM/sinh honeydata là **bám bài**, không
phải thiếu bước cần bổ sung. API vẫn cho phép caller khác gửi `files` trực tiếp;
`honeydata:false` riêng lẻ không cấm mọi nội dung được cung cấp sẵn. Kết luận
trên dựa cả config **và đường request controller**, chưa khẳng định mọi chi tiết
khác của Exp2 đã giống bài.

## 3. Exp4 có số cụ thể; thiếu thống kê tái lập

**Xác minh — [§4.5.1–4.5.2, tr. 13](../../1-s2.0-S138912862600215X-main.pdf#page=13):**
hai Raspberry Pi 4, mô tả bản **4 GB RAM**, cùng LAN; một chạy controller,
một mô phỏng client/Attacker. Giữ flow/rule, kích hoạt packet **100**.
Hai điều kiện normal/saturated; load gây saturation thấp hơn Exp1, không nêu
giá trị load. Kết quả không chỉ định tính:

| Metric | Normal — số ghi trong văn bản | Saturated — số ghi trong văn bản |
|---|---|---|
| Latency | khoảng **150 ms**, ổn định khi attack | vượt **500 ms**, dao động mạnh |
| RAM | khoảng **1300 MB** | vượt **2800 MB** |
| CPU | gần **20%** | trên **90**, đỉnh **100%**; đơn vị % theo ngữ cảnh |

**Đã xem hình — [Fig. 8, tr. 14](../../1-s2.0-S138912862600215X-main.pdf#page=14):**
ba đồ thị theo packet number, khoảng **0–120**; đánh dấu vùng attack quanh
**100**. Latency xanh gần150ms, đỏ dao động khoảng350–600ms; RAM xanh thường
quanh1350–1500MB, có đỉnh gần1750MB ở vùng attack, đỏ quanh2700–3100MB;
CPU xanh thường22–24%, đỏ quanh94–96%, có nhô nhỏ gần vùng attack.
**Các khoảng này chỉ là ước lượng bằng mắt từ hình**, không phải raw data,
mean/SD hoặc số chính xác được tác giả liệt kê. Hình RAM/CPU không khớp sát
mọi số xấp xỉ trong văn bản; đặc biệt không đọc được đỉnh CPU100% từ nét đỏ.
Giữ riêng văn bản và ước lượng, không âm thầm thay số.

**Chưa biết:** N/lần lặp, SD/CI/error bars, cách lấy mẫu và tổng hợp,
định nghĩa latency cụ thể, phạm vi đo RAM/CPU (process/controller hay toàn máy),
cách chuẩn hóa CPU theo core, rate/background traffic và ngưỡng saturation,
Pi CPU clock/OS/kernel/NIC/storage/nguồn/thermal state. Mô tả hai Pi trong
§4.5.1 không đủ ánh xạ mọi biểu tượng máy trong Fig. 7 sang thiết bị thực.
Không đủ thông tin để khẳng định tái lập chính xác số Fig. 8 chỉ từ PDF.

## 4. Exp1/Exp4: phạm vi CPU/RAM và hướng cải thiện hợp lệ

**Xác minh — PDF:** [§4.1, tr. 8](../../1-s2.0-S138912862600215X-main.pdf#page=8)
triển khai topology trên máy i7-6700 3.40GHz/16GB RAM.
[§4.2.2, tr. 9](../../1-s2.0-S138912862600215X-main.pdf#page=9) nói RAM/CPU đo
tại SDN Controller; không chỉ rõ PID Ryu, toàn host, container hay nhóm dịch vụ;
không công bố mẫu số CPU một core hay toàn máy. Cùng host có topology Mininet
không đồng nghĩa đã xác nhận tất cả tài nguyên host được tính vào biểu đồ.
[§4.2.2, tr. 10](../../1-s2.0-S138912862600215X-main.pdf#page=10) mô tả ICMP
song song gây quá tải; normal RAM660–760MB/CPU11.6–12.6%; saturated
RAM2200–3000MB/CPU69–75%. Exp4 nói hai Pi riêng vai trò; vị trí chính xác
Snort/OVS và scope tài nguyên chưa được mô tả đủ để xác nhận colocation.

**Xác minh — rebuild đo gì:**

- [Recorder](../../controller/rcd_controller/app.py#L83) đọc `/proc/self`:
  `proc_rss_mb` = RSS **riêng process Ryu**, đơn vị thực MiB;
  `proc_cpu_pct` =100×CPU seconds/wall seconds, **100% tương ứng một core**.
  `cg_mem_mb`/`cg_cpu_pct` lưu riêng cgroup, không được dùng làm cột RAM/CPU
  controller trong aggregate/figure hiện tại.
- [HostMonitor](../../rcd/netexp/run_exp1.py#L57) đo **toàn host** bằng psutil:
  CPU hệ thống và RAM `(total-available)/2**20`. Bao gồm mọi workload host,
  không chỉ controller. [analyze_exp1.py](../../rcd/netexp/analyze_exp1.py)
  giữ process/host riêng, RAM summary là mean của **max RSS mỗi lượt**,
  CPU summary là mean CPU trong các mẫu ghép với packet; không phải cùng
  thống kê một điểm bất kỳ trong Fig. 4/8.
- [run_exp4.py](../../rcd/netexp/run_exp4.py) dùng quota **0.30 core host**,
  period10ms, limit4GiB; analyzer tùy chọn `--cpu-fraction 0.30` chia CPU
  process cho0.30. Đây là giả định mô phỏng, chưa có benchmark đối chiếu Pi.
  **Sai khác cụ thể:** docstring nói budget cả controller/IDS nhưng
  [compose.yaml](../../compose.yaml#L33) chỉ gắn quota/memory limit cho
  **controller**. IDS riêng; lab chứa Mininet/OVS không có cùng limit.
  Limit4GiB là **trần**, không khiến process dùng4GiB.

**Dữ liệu official hiện có** — đọc trực tiếp
[Exp1 aggregate](../../results/official/exp1/aggregate.csv),
[Exp4 aggregate](../../results/official/exp4/aggregate.csv), không chạy lại:

| Cohort | RTT mean, ms | RSS max mean/lượt, MiB | CPU process mean, % |
|---|---:|---:|---:|
| Exp1 one normal | 152.690541 | 50.214286 | 1.500017 |
| Exp1 one saturated | 374.160027 | 50.514286 | 99.926629 |
| Exp1 seq normal | 152.951673 | 50.228571 | 1.481640 |
| Exp1 seq saturated | 362.302473 | 50.642857 | 99.958669 |
| Exp1 two normal | 153.045751 | 50.214286 | 1.772726 |
| Exp1 two saturated | 359.291369 | 50.628571 | 100.020006 |
| Exp4 one normal | 152.720804 | 50.250000 | 5.015694 |
| Exp4 one saturated | 407.801276 | 50.700000 | 99.782315 |

Exp1 CPU:100%=một core host; Exp4 CPU:đã chia quota0.30. Exp1 có7 lượt/case,
`two` có14 hàng attacker nhưng chỉ7 lần chạy độc lập; Exp4 có6 lượt/điều kiện.

**Suy luận nguyên nhân:** Ryu RSS50MiB không thể đối chiếu trực tiếp với RAM
controller660–3000MB khi PDF không định nghĩa scope; MB/MiB chỉ lệch4.86%,
không giải thích chênh hàng chục lần. Whole-host RAM official khoảng3–7GiB
cũng không phải thay thế hợp lệ cho phạm vi chưa biết. Ryu gần một core ở
sat phù hợp với [table-miss/packet_in](../../controller/rcd_controller/app.py#L177)
đưa ICMP qua controller rồi PacketOut và
[saturators closed-loop](../../lab/exp1.py#L109) chạy `ping -f -l 25`;
PDF không cho offered rate, nên chưa xác nhận đây là tải giống bài.
ICMP không tạo TCP flow-state trong nhánh `handle_tcp`; vì vậy không thể suy
từ số saturator rằng RSS phải tăng như mô tả state/buffer trong bài. Khác
CPU/OS/Python/thành phần và workload là các ứng viên giải thích, chưa đo tách.

**Cải thiện hợp lệ để thử:** đo riêng Ryu/IDS/OVS và toàn máy cùng lúc, ghi
scope/CPU denominator/cgroup throttle/packet-in rate; giữ raw, không thay nhãn
process thành system. Dùng ICMP với rate/preload công bố, khảo sát tải từ normal
đến saturation rồi chốt regime bằng khả năng phục vụ/queue/CPU và đối chứng
không redirect. Nếu tiếp tục Exp4 giả lập, công bố scope budget thực tế;
benchmark quota với Pi hoặc ghi rõ chưa hiệu chuẩn. Muốn tái lập vật lý cần
Pi4 thật. Chỉ tối ưu xử lý/placement khi vẫn giữ IDS quan sát và session
handover, so cùng offered load; không thêm memory/CPU vô ích để khớp biểu đồ.

**Ngưỡng3ms:** PDF tr.10 mô tả deviation≤3ms ở **Exp1 normal**; saturated
cho latency200–500ms và jitter do quá tải. Exp4 tr.13 còn ghi saturated>500ms.
Vì vậy `latency_dev_le_3ms` trong analyzer là chỉ số rebuild tự áp dụng khi
đánh cả saturated, **không phải acceptance threshold bài cho Exp1/Exp4 sat**.
Đồng thời PDF không công bố chính xác cửa sổ/baseline median để suy ra cùng
định nghĩa `rtt_dev_at_attack`; cần báo đối chứng jitter thay vì coi mọi
deviation>3ms lúc sat là thất bại bám bài.

**Trial tối thiểu, chưa chạy:** giữ10 ICMP hosts (<Exp1:30), period/quota
controller cũ; thêm override limit IDS rồi so baseline giữ nguyên với preload
25→5, giữ count/flow/delay và có đối chứng không redirect để tách jitter. Đây
là trial kết hợp, không quy riêng cải thiện cho IDS hay preload. Ghi
actual packet rate/queue/throttle, ít nhất3 cặp nếu thời gian cho phép. Gắn
IDS quota0.30core/4GiB **riêng** là trial hạn chế từng dịch vụ, không được gọi
là toàn Pi0.30core/4GiB: tổng hai trần thành0.60core/8GiB. Muốn mô phỏng một
platform dùng chung thì controller+IDS cần parent cgroup **chung** và còn phải
quyết định scope OVS/kernel; PDF không đủ để chốt placement này. Không tối ưu
preload/quota chỉ nhằm đạt CPU/RAM tác giả, không promote trước kiểm chức năng.

## 5. Audit KS trên PCAP hiện có

Công thức chuẩn của kiểm định hai mẫu:

$$D_{n,m}=\sup_x |F_n(x)-G_m(x)|.$$

F/G là ECDF hai tập IPI; **D không phải p-value**. Code dùng `.pvalue` của
`scipy.stats.ks_2samp`, hai phía. Bản chạy local SciPy1.17.1, n=m=500;
API/mô tả chuẩn tại [SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.ks_2samp.html).
P-value chuẩn có giả định mẫu độc lập/phân phối liên tục; packet train/timestamp
ties cần thận trọng diễn giải, không xem p cao là chứng minh vô hình tuyệt đối.

[Audit giữ nguyên PCAP](../../results/trial/exp1_tls/ks_definition_audit_20261026/README.md)
đã kiểm **32.937 test**: D bằng ECDF thủ công lệch tối đa1.11e-16 so SciPy;
`auto=exact` cho mọi test; exact/asymp không làm đổi test nào qua ngưỡng0.10.
Vậy chưa thấy lỗi công thức/tính nhầm D thành p; đổi phương pháp tính tail
probability không giải quyết sai lệch hiện có.

Điểm chưa xác nhận là **thiết kế lấy mẫu**. Analyzer chính hiện ghép lần redirect
với control trên20s cùng offset sau handover_done, chia500 IPI rời và lấy min p.
Đây là quy ước rebuild N14, không phải đặc tả tác giả đã công bố.

Ví dụ H2 OVS/16stream, cùng raw PCAP, bulk mọi TCP:

| Cách so mẫu | Số test | p nhỏ nhất | Test trượt p>0.10 |
|---|---:|---:|---:|
| Primary: redirect/control,20s,chunk500 | 171 | 1.62e-9 | 68 |
| Cùng run,500 trước/500 sau handover_start | 1 | 0.0348 | 1 |
| Cùng run,500 trước/500 sau handover_done | 1 | 0.292 | 0 |
| Cùng run,chunk500 liên tiếp sau handover_done | 171 | 1.89e-4 | 17 |

Không chọn riêng hàng p cao để tuyên bố tái lập. Audit còn giữ mọi variant về
chiều gói/payload/boundary, repeat control và trường hợp thiếu500 mẫu. SSH thường
chưa có500 IPI trước alert nên phép so local pre/post đó không thực hiện được;
không padding/gom thêm luồng. Công thức chưa sai, nhưng cách lấy mẫu có thể khác
bài; cần script/raw PCAP hoặc đặc tả từ tác giả để xác nhận tương đương Table2.

Primary hiện được giữ để so kỹ thuật trên cùng tiêu chí. Nhãn chính xác là
“KS chưa đạt theo quy ước rebuild”; chưa khẳng định mọi cách lấy mẫu của tác giả
đã được tái lập và thất bại. Không sửa packet/timestamp hoặc nới threshold.

## 6. Trả lời năm câu hỏi và audit mở rộng — 2026-10-27

[Audit mới](../analysis/ks-sampling-audit-20261027.md) tách rõ nguồn công bố,
quy ước rebuild và phần chưa biết; có D thực tế, công thức ECDF, quy trình dựng
hai mẫu, thư viện/version/tham số, exact/asymp/null assumptions. Giữ audit32.937
phép trước ở phần5 như lịch sử, không gộp thành N mạng mới. Bài không đủ thông tin
chọn duy nhất pre/post hay control, 500/mẫu hay tổng; không kết luận tác giả sai.

## 7. Kiểm độ phân giải capture — 2026-10-27

[Native-ns9run](../../results/trial/exp1_tls/timestamp_ns_20261027/README.md) giữ cùng
packet records/timebounds/500IPI; floor-us làm354/2052windowverdict đổi, nhưng cảns
vàus đều0/3primaryKS. Đây là ảnh hưởng lượng tử hóa, chưa là lỗi công thức hoặc
bằng chứng tác giả dùng resolution nào. Controls cũng trượt; không sửa primary.
Precision không bảo đảm accuracy/hardwaretimestamps. Kiểmnghiệm không xác nhận
hai mẫu/windowaggregation của tác giả vì paper/upstream chưa cung cấp đặc tả đó.
