# Exp1 — định nghĩa tiêu chí chung baseline/full/ablation

Ngày ghi: 2026-11-05, baseline official đang chạy. Đây là mô tả công thức của
analyzer đã được khóa trong snapshot baseline, không phải đăng ký trước khi đo.
User yêu cầu đo cùng bộ tiêu chí ngay trên baseline, so baseline–full trước,
sau đó dùng ablation để phân tích đóng góp. Không đổi workload, rule, tài nguyên
hay source đang chạy để bổ sung phép đo.

Sauchốtfull, gomT+Clock thànhnhómtransportT*: ablationbỏcảhai, giữtoànbộ
metricT vàClock dướiđây trongbảngbaseline/full/baablation. Côngthứckhôngđổi;
soT/Clockriêng từscreening làphântíchbổsung, khôngbảngablationchínhthứtư.

Nguồn tính: [analyzer](../../rcd/netexp/analyze_exp1_integrity.py), hàm
`audit_run` (từng flow), `run_metrics` (từng lượt). Snapshot analyzer của baseline
`paper_baseline_20261105` đã kiểm SHA khớp manifest và source hiện hành.
`integrity_run.json` được ghi sau mỗi lượt; `run_metrics.csv` và
`aggregate_by_run.csv` được runner tạo khi campaign hoàn tất. Chưa có số tổng
kết official; kiểm snapshot không đồng nghĩa toàn campaign đã hoàn tất.

## Mẫu, nguồn và cửa sổ

- Một lượt là một mẫu độc lập để tổng hợp; ca two có hai attacker vẫn N=1.
  Mỗi attacker có Nreq=250. Primary đủ one/two/seq × nosat/sat; probe echo-ID
  riêng seq/nosat, áp cùng baseline/full/ablation và control tương ứng.
- `rtt_a*.csv`: ID, reply, thời điểm gửi, RTT bằng `perf_counter`.
  `victim.csv`/`honey.csv`: nối các recv chunk theo client/socket/endpoint rồi
  parse ID; không coi TCP split/coalesce thông thường là mất request.
  `a*.pcap`: dấu vết tại attacker; `post_collector_*.pcap`: độ phủ IDS.
  `controller/events.csv`, `samples.csv`, `host_samples.csv`, báo cáo bộ phát,
  `ids_stdout.txt`: sự kiện, tài nguyên và chất lượng phép đo.
- Fingerprint/window: chỉ server segment có payload. Pre trước handover_start
  đầu tiên 1 s; post sau handover_done cuối cùng 1 s. Control không redirect
  dùng thời điểm gửi request100, thêm200 cho seq, làm mốc nominal.
  Nếu thiếu sự kiện handover, analyzer cũng dùng nominal; phải giữ route status
  cạnh metric, không suy có chuyển giao chỉ vì tồn tại pre/post.
- Clock có từng phase sau mỗi handover, loại 1 s hai bên. Mọi metric phải giữ
  phạm vi: toàn lượt, quanh mốc nominal hay phase sau handover thực tế.

## T — dấu vết transport

| Tên output | Công thức/cách tính | Đơn vị, gộp theo lượt |
|---|---|---|
| `header_changed_any` | Mỗi packet có chữ ký (độ dài IP+TCP header, danh sách loại TCP option theo đúng thứ tự). So tập chữ ký pre với post; khác tập → flow đổi fingerprint | Boolean; OR qua các flow, chỉ xác định khi mọi flow có cả pre/post |
| `post_missing_timestamp_fraction` | Số server data segment post không có option timestamp / tổng server data segment post | Tỷ lệ 0–1 từng flow; trung bình các flow đo được |
| `window_post_pre_ratio_max` | W=advertised_window × 2^window_scale từ SYN server; ratio=median(Wpost)/median(Wpre) | Không đơn vị; lấy ratio lớn nhất qua flow đo được; gần1 là ổn định hơn |

Giới hạn: fingerprint trên chỉ đo cấu trúc header/options, không xác nhận mọi
giá trị option/OS fingerprint đều giống. Ratio max có thể che một flow giảm
window; phải đọc cả ratio từng flow. Pre–post cuối ở ca seq có thể bỏ sót dấu
vết chỉ xuất hiện trong phase honey giữa hai lần chuyển; không tuyên bố toàn
phiên không đổi từ một Boolean này. PCAP giữ để phân tích từng phase bổ sung
giống nhau cho mọi phương pháp; chưa coi phân tích bổ sung đó đã triển khai.

## H — request/reply và dấu vết replay

Gọi E={1,…,250}; c_i là số lần ID i xuất hiện trong log nhận của victim+honey
sau khi nối stream theo socket.

| Tên output | Công thức/cách tính | Đơn vị, gộp theo lượt |
|---|---|---|
| `backend_request_coverage_min` | Số ID thuộc E có c_i≥1 /250 | Tỷ lệ; lấy min qua attacker |
| `backend_missing_total` | Tổng số ID thuộc E không xuất hiện tại backend | ID; cộng các attacker |
| `backend_duplicate_executions` | Σ_i max(c_i−1,0), trên các ID parse được | Lần nhận request dư; cộng các attacker |
| `server_repeated_start_seq` | Duyệt server data segment tại attacker: tăng1 nếu TCP sequence bắt đầu đã xuất hiện trước trong lượt | Segment; cộng các attacker |
| `reply_coverage_min` | Số reply đúng nội dung mong đợi /250, kể cả khi phiên kết thúc sớm | Tỷ lệ; lấy min qua attacker |
| `reply_id_mismatches` | Probe echo-ID: đếm reply đúng mẫu cú pháp nhưng ID khác request đang chờ | Reply; cộng các attacker; primary không echo là N/A |
| `reply_id_accuracy` | Probe: số reply đúng /số reply nhận được | Tỷ lệ từng flow; phải kèm coverage/250 để không che EOF/timeout |
| `verified_echo_success_all` | Mọi flow có250 reply đúng, không thiếu ID backend, không có byte backend ngoài mẫu request | Boolean; chỉ probe echo-ID |

Tên `backend_duplicate_executions` là proxy từ log nhận request, không chứng
minh tác dụng phụ nghiệp vụ đã thực thi hai lần. Repeated start sequence là
dấu vết quan sát được, không phải bộ phân loại TCP retransmission đầy đủ.
Primary reply cố định chỉ kiểm nội dung cố định; không chứng minh reply gắn
đúng request. Probe echo-ID bổ sung để phát hiện điểm mù này, không thay primary.
Reply sai mẫu đếm riêng `reply_shape_errors`; byte backend ngoài mẫu đếm riêng
`backend_unparsed_bytes`. Không nhận đủ250 vẫn giữ mẫu và tính thiếu phần còn lại.

## L — xử lý tải nền và timing

| Tên output | Công thức/cách tính | Đơn vị, gộp theo lượt |
|---|---|---|
| `ctrl_cpu_mean`, `ctrl_cpu_p95` | Mỗi mẫu CPU%=100×ΔCPU_process_seconds/Δwall_seconds; lấy mean hoặc quantile0.95 của các mẫu trong workload | % của một logical CPU; 100%=một logical CPU bận hoàn toàn, không phải100% toàn host |
| `packet_in_per_s` | (counter PacketIn cuối−đầu)/(thời điểm mẫu cuối−đầu) | Sự kiện/s; cần ít nhất2 mẫu |
| `ctrl_rss_max` | Max VmRSS trong cửa sổ workload, đổi KiB/1024 | MiB; không đồng nhất memory limit hay RAM toàn host |
| `rtt_mean_clients` | Từng attacker: mean RTT các reply nhận được; sau đó mean các attacker đo được | ms; RTT reply sai vẫn là thời gian chờ quan sát, correctness báo riêng |
| `rtt_p99_worst_client` | Từng attacker: quantile0.99 RTT, NumPy nội suy tuyến tính mặc định; lấy max các attacker đo được | ms |
| `rtt_max_worst_client` | Max RTT quan sát của tất cả attacker | ms |
| `p99_minus_control_ms` | p99_worst(method)−p99_worst(no-redirect control ghép cùng case/env/probe/rep và engine/cache tương ứng) | ms; tầng báo cáo bổ sung từ `control_map.json`, không nằm trong `run_metrics` gốc |
| `rtt_nominal_attack_deviation_worst` | Mỗi attacker: max \|RTT_i−median(RTT_j)\|; j=50…94; i=98…105, thêm198…205 cho seq; lấy max các attacker | ms; quanh mốc nominal, không tự coi là cửa sổ chuyển thực tế khi alert lệch |

Cửa sổ tài nguyên: từ request đầu tới kết thúc reply cuối; row không có RTT
dùng cộng10 s theo analyzer. Nếu không có mẫu trong cửa sổ, analyzer hiện dùng
toàn samples file; phải nêu fallback khi audit. CPU/RSS process, cgroup và
host là scope khác nhau; không cộng hoặc thay thế tùy ý.

L giảm CPU/PacketIn là lợi ích tài nguyên. Muốn kết luận giúp đánh lừa cần thêm
lợi ích timing/gián đoạn/đúng redirect dưới cùng load; không dùng CPU thay bằng
chứng attacker-visible. Báo cả raw RTT và phần chênh control; so hai phương pháp
thì so cả chênh-control của chúng, không chỉ raw p99.

## Clock — độ liên tục đồng hồ TCP

Phân biệt cơ chế và phép đo: `ts_wallclock` hiện bùoffset bằng
round((t_SYNACK_honey−t_last_TS_victim)×1000)tick, giả định Linux lab1kHz.
Chỉ dùng mốc SYN/ACK, không dùng lúc cắt muộn hơn để tránh tính trùng.
Đây là sửa giá trị header TCP; đồng hồOS/governor/NTP giữ nguyên. Metric dưới
đây học rate từ dữ liệu pre, không ép kết quả đo phải có slope1kHz. Cơ chế
chưa được xác nhận tổng quát trên backend có tần sốTS khác.

Tại attacker lấy (t_i, TSval_i) từ server data segment có timestamp. Gỡ wrap
32-bit quanh điểm đầu: y_i=((TSval_i−TSval_0+2^31) mod 2^32)−2^31;
x_i=t_i−t_0 (s). Fit OLS y=a·x+b trên pre; cần ≥20 điểm và span≥1 s, a>0.

Với phase k: e_k=median(y_i−a·x_i−b)×1000/a (ms), các điểm sau
handover_done_k+1 s và trước handover_start_(k+1)−1 s; phase cuối không có
mốc trên. `timestamp_phase_residual_ms` lưu e_k từng phase;
`timestamp_clock_residual_abs_max_ms`=max_k |e_k|, sau đó max qua flow đo được.
`timestamp_pre_rate_hz`=a, không mặc định mọi stack có clock1kHz.

Thiếu TS/pre/phase hợp lệ → null/unknown, không biến thành0 ms. Max hiện lấy
trên các phase/flow đo được nên phải báo số phase/flow có dữ liệu cạnh kết quả.
Baseline bỏ options có thể không đo được clock; khi đó phải báo **timestamp
biến mất** ở tiêu chí T, không gọi baseline có clock tốt hơn. Residual nhỏ
chưa bằng tỷ lệ attacker phát hiện thấp; bộ dò và false-positive/true-positive
chưa được thực nghiệm trong screening này.

## Điều kiện chức năng và chất lượng, đo mọi nhánh

- `handover_route_success_all`: mọi flow có đúng danh sách cổng hoàn tất:
  [2] với one/two, [2,1] với seq, [] với no-redirect control. Đây là xác nhận
  route từ event controller; log backend/PCAP kiểm chứng độc lập luồng dữ liệu.
- `alert_schedule_success_all`: mọi flow có đúng hai alert ghép logical ID
  [[100],[200]]. Rule lặp mỗi100 packet nên one/two vẫn ghi alert200 dù policy
  bỏ qua redirect lặp; seq dùng để chuyển về. Logical request ID khác ordinal
  PSH vật lý khi split/coalesce/retrans. Không ép detector để đạt lịch.
- `attack_window_coverage_min`: số RTT nhận ở vùng nominal nêu trên /8 hoặc16,
  lấy min flow. Thiếu vùng này phải báo cạnh độ lệch RTT.
- `capture_missing_ids`: ID đã ghi gửi ở client nhưng không parse thấy tại
  attacker PCAP; `ids_missing_sent_ids`: ID thấy tại attacker nhưng không thấy
  collector IDS. Cộng qua flow; parser packet không bảo đảm tái lắp stream đầy
  đủ nếu token ID bị chia segment. Collector đầy đủ không tự chứng minh Snort
  đã xử lý đủ.
- `rst_seen`: số segment có RST trong PCAP attacker, cộng các flow.
- Actual ICMP request PPS=Σ achieved_send_pps của generator;
  rate_fraction=actual/nominal; nominal2000 ởsat, đủ30report. Đây là tốc độ báo
  gửi của generator, không tự đồng nhất packet được victim/IDS nhận.
- DAQ received/dropped lấy counter Snort; không có counter là unknown,
  không ghi drop0. Host clock step=max \|Δ(epoch−monotonic)\|×1000 ms.
  Audit thêm image/cpuset/RAM/source SHA từng lượt; không coi cpuset là OS
  isolation tuyệt đối.

## Bảng so sánh và thống kê

1. Baseline riêng: từng case/env/probe có Nplanned=20; n_valid mỗi metric,
   mean=Σx/n, sample SD=√(Σ(x−mean)^2/(n−1)); n<2 không có sample SD.
   Boolean: successes/n_known, Wilson95% CI; luôn kèm unknown/Nplanned.
2. Baseline–full: dùng cùng định nghĩa/cửa sổ, bảng cạnh nhau trước bảng ablation.
   Baseline và full chạy hai campaign khác thời điểm nên cùng số rep **không**
   tự tạo matched pair. Báo chênh trung bình và uncertainty phù hợp mẫu độc lập,
   matched no-redirect controls trong từng campaign, nêu confound thời điểm/boot.
3. Full–ablation: sau chốt thiết kế, xen kẽ/ghép theo block/case/env/probe.
   Báo chênh trong cặp, N cặp thật, CI95%; không ghép khác boot tùy ý. Screening
   cũ báo riêng4+4 theo boot, không nhập pilot hoặc partial block vào N8.
4. Tỷ lệ chức năng/route tính trên toàn bộ lượt dự kiến, lỗi giữ nguyên.
   Trace sau redirect báo riêng trên lượt route thành công và denominator rõ;
   lượt không redirect không được tính là đánh lừa thành công. Null không đổi0.
   Không dùng chỉ n_valid để che mất functional failures.

Báo cáo chính thức phải có các cột metric này ngay ở baseline; metric không áp
dụng (echo-ID trong primary, ICMP ởnosat) khác thiếu dữ liệu và khác thất bại.
Các output tổng hợp có thể chưa liệt kê hết metric trong một bảng ngắn; raw
per-flow/per-run vẫn phải giữ. Không sửa source baseline đang đo; bổ sung bảng
phân tích offline từ artefact đã ghi, áp đồng nhất mọi nhánh.

Sau sự cốtimeoutbaseline: báo thêm `run_completed`, `run_timed_out`,
`run_returncode`, `metadata_origin`; metadata khôi phục từ invocation khác lab
hoàn tất. Generator thiếu report → actualrate unknown trong bảng audit.
[Protocol khôi phục](exp1-baseline-recovery-20261105.md) giữfailure/rerun minh bạch.

UserchốtWARNING30choallofficialbranchesngày2026-11-06. Côngthứcanalyzer
khôngđổi. Thêmquality/provenance`startup.json`,`allocation_before_workload`
vàplatformendpointsbefore/aftercaptured_at; auditrequiređúngresources/command/
servicesrunningtrướcphátworkload vàallocationkhớpsaulượt. Khôngđưaquality
startupthànhđiểmđánhlừa; failuremethod/appđãghiđủvẫnlàoutcome.
