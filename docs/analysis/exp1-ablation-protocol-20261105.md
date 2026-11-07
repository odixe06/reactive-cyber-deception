# Exp1 không mã hóa — mục đích nhóm cải tiến và protocol

Đây là thiết kế trước screening; các bước pilot/screening dưới đây giữ để giải
thích thiết kế. Kết quả8lượt/cell và ràtrialcũ ở [module selection](exp1-module-selection-20261105.md),
công thức áp dụng cảbaseline ở [metrics](exp1-metrics-20261105.md), trạng thái
officialbaseline ở [handover](../operation/handover.md). User cho phép giữL;
tổ hợp đãchốtTHL+Clock, gomT+Clock thànhT*, baablationbỏT*/H/L. Những nhãn ứngviên ởphần
thiếtkế cũ dướiđây khôngthay quyếtđịnhmới này.
Baseline và nguồn
cấu hình ở [reconstruction](exp1-baseline-reconstruction-20261105.md), quyết
định user ở [decisions](../decisions.md). Tải ICMP đã khóa2000 request PPS theo
[calibration/receipt](../../results/trial/exp1/icmp_capacity_20261105/README.md).

User chốt: thực nghiệm module/các tổ hợp trước, chọn full sau, rồi mới chốt
ablation. Các tên full/without_* hiện là nhãn ứng viên kỹ thuật. Pilot N=1 kiểm
khả năng chạy và instrumentation; chưa đủ chọn hiệu quả, cần lặp trước kết luận.
Toàn bộ raw đã có trước campaign mới là trial, kể cả từng được gọi official.

## Mỗi nhóm phải giải quyết dấu vết gì?

| Nhóm | Kỹ thuật gộp cùng vấn đề | Mục đích | Metric chung, đo cả baseline/ablation/full |
|---|---|---|---|
| T: dấu vết TCP | Giữ options; dịch TSval/TSecr và SACK; rescale advertised window | TCP trước/sau chuyển không bộc lộ stack/connection mới | Header/options fingerprint, mất timestamp sau chuyển, window effective post/pre, repeated seq, RTT/loss |
| H: tính liên tục khi handover | Chờ quiescent, giữ byte chưa trả lời, buffer/replay trong lúc chuyển | Tránh bỏ/sai request hoặc lộ ngắt quãng khi cắt/restore | Backend request coverage, byte ngoài format, duplicate execution (tách replay có chủ đích), echo-ID correctness ở probe, RTTp99/max và vùng handover |
| L: cách ly tải nền | OVS forwarding ICMP chính xác thay PacketIn/PacketOut từng gói, vẫn quan sát IDS theo thiết kế | Giảm tranh CPU/queue với protected TCP khi có tải | Offered/actual ICMP PPS, controller CPU/cgroup/RAM, PacketIn/s, latency tail, alert/cut offset và mất reply |

T chỉ bỏ dịch metadata, giữ cơ chế seq/ack cốt lõi. H ablation bỏ safe-cut và
quay về replay payload cuối, giữ T/L. L ablation giữ ICMP reactive, giữ T/H.
Thêm flag mặc định không đổi rebuild cũ; phải pilot xác nhận ablation chỉ tắt
nhóm mô tả. Cờ: preserve_transport_metadata, handover_integrity, icmp_flow_cache.
H-off chuyển tiếp packet tới backend hiện tại trong lúc bắt tay thay vì buffer;
replay payload cuối được căn reply theo ACK của request đó như source. Không
được căn reply đã trả lời thành byte mới để cố tạo lỗi application.

State riêng từng flow/cổng attacker là yêu cầu Algorithm1/ca two của bài, đã
thuộc baseline, không gọi là đóng góp mới. Bắt tay honey ngay lúc alert vốn
có trong source, không được ghi thành cải tiến mới. L không được bỏ protected
TCP khỏi IDS để giảm tải; actual PPS và quan sát IDS phải được kiểm.

## Các ứng viên, chưa chốt ablation

1. Baseline: source TCP tác giả nguyên SHA256 + lớp bao theo bài.
2. Full: T+H+L, cùng topology/workload/rule/CPU/RAM.
3. Full−T, Full−H, Full−L: leave-one-group-out trên cùng implementation full.
4. No-redirect controls phục vụ đánh giá nhiễu timing: baseline, full, reactive
   ICMP full−L. T/H không làm việc khi không redirect nên có thể dùng chung
   control tương ứng; phải ghi mapping, không giả định control của một engine
   đại diện engine khác.

So baseline/full cho hiệu quả toàn phương pháp; so full với từng ablation cho
đóng góp nhóm. Chênh lệch baseline/full còn chứa khác biệt implementation, nên
không tự quy toàn bộ chênh lệch cho một kỹ thuật. Nhóm không có lợi/hồi quy phải
báo như đo được; không thay metric/ngưỡng sau khi nhìn kết quả.

## Workload và phép đo

- Primary: one/two/seq × nosat/sat,250 request/attacker, cùng rule separate,
  không sleep giữa request/reply, payload và reply kiểu source. noLLM/noVM clone.
- Probe ứng dụng: plaintext line echo có ID request/response, cùng
  baseline/full/ablation, ưu tiên seq/nosat vì pilot chỉ ra đủ reply vẫn có
  request không thấy ở backend. Probe ghi là bổ sung ngoài workload paper;
  không thay primary. Đã triển khai --echo-lines và test split/coalesced stream;
  scope seq/nosat, thiếu delimiter là lỗi framing. Pilot trước20/cell.
- Các cửa sổ fingerprint pre/post loại1s quanh start/done để tránh trộn response
  victim đang trên link150ms. Control dùng mốc nominal request100/200. Cửa sổ
  RTT quanh attack theo analyzer legacy chỉ là quy ước rebuild, không đặc tả bài.
- Backend CSV là recv chunks: phải nối theo client/endpoint trước phân tích,
  không coi split/coalesced recv bình thường là mất request. Replay có chủ đích
  ở100/200 không tự đồng nghĩa client nhận reply trùng.
- NoRST/no missing reply không chứng minh app đúng. Đếm coverage request ở
  backend, reply shape và capture coverage riêng. Timeout/EOF tính thiếu toàn
  bộ phần còn lại tới250, không bỏ mẫu. Thất bại phương pháp giữ trong cohort.

`rcd.netexp.analyze_exp1_integrity` ghi integrity.json theo flow,
run_metrics.csv một dòng/lượt, aggregate_by_run.csv mean±SD và N_runs. Hai
attacker trong một lần chạy vẫn N=1; không dùng cột rounds của aggregate legacy
(đếm flow rows) làm số lần lặp. Phải thêm paired CI cho full−ablation ở báo cáo
cuối và phân tích tại đơn vị run, không xem250 packet là250 replicate.
RTT mới dùng perf_counter, epoch dùng ghép events/PCAP; lưu đồng thời epoch/
monotonic/raw của host để audit clock. Với probe, recv delay và correctness báo
riêng; reply sai ID không phải ứng dụng thành công. Capture snaplen0; đo
protected request coverage ở IDS, lưu Snort DAQ stats; CPU process/whole-host
riêng. Alert requestID đọc từ packet trong alert khi có; lịch request markers
100/200 báo riêng với counter/packet/retrans thực tế, không quy thiếu alert
thành lỗi handover mà bỏ qua detector.

## Khóa load trước campaign

30 nguồn ICMP, payload56 byte; absolute-deadline paced sender không catch-up
burst. Quét300/600/1000/2000/3000/6000 request PPS. Chọn mức đầu tiên mà **control
không redirect** có median controller CPU≥80%, actual request PPS≥90% nominal,
đủ30 report generator và thực sự thấy alert100; xác nhận thêm hai cặp. Nếu
không có mức phù hợp/không ổn định thì chưa khóa load. Không dùng RTT200–500ms
hay RAM bài để chọn. Outcome redirect không tham gia chọn load.

Source demo chỉ có TCP/ARP nên lớp bao baseline bổ sung ICMP L2 PacketOut bình
thường để tạo các ICMP connection bài mô tả; không cache/offload. Bổ sung này
không đổi thân hàm migration tác giả và phải ghi rõ trong fidelity audit.

## Cohort và phân loại kết quả

Sau khóa cấu hình,20 lượt/cell, xen kẽ thứ tự các nhánh với seed ghi manifest;
cùng ngân sách đã duyệt, source/image/config frozen, actual allocation kiểm
từng run. Mean±SD/CI, N thực và tỉ lệ đạt; không chọn riêng run đẹp.

`results/official/exp1/<campaign>/baseline/`, `ablation_no_<nhóm>/`, `full/`, controls và
probe có mapping rõ. Pilot/hiệu chuẩn/cấu hình không chọn giữ results/trial.
Run dưới cấu hình đã khóa nhưng phương pháp thất bại vẫn thuộc cohort chính,
không đẩy sang trial chỉ vì kết quả kém. Lỗi capture/helper/ngoại cảnh phải giữ
receipt và phân loại nguyên nhân riêng trước quyết định đo lại.

Module bổ sung có thể cân nhắc nếu còn dấu vết: wallclock-corrected TCP timestamp
(đã có trial Exp2). Chỉ thêm khi pilot chỉ ra TS clock còn lệch sau handover,
kèm residual TS-vs-time và ablation riêng; chưa tự ghép vào full để tăng số kỹ
thuật. Không tái dùng stealth monitor false-alarm cao mà chưa hiệu chuẩn lại.

## Bước thực nghiệm module sau pilot23

Pilot23 đã audit; [kết quả/giới hạn](../../results/trial/exp1/module_pilot_20261105_v2/README.md).
Không chọn full từ N=1. H giảm replay execution nhưng reply-ID chưa khác;
L giảm CPU nhưng RTT chưa cải thiện, phải giữ kết luận trung tính đó.

Ứng viên timestamp_clock: T+H+L + ts_wallclock=true (module đã có, chưa kiểm
trong Exp1 mới). Chỉ đổi một flag, không sửa baseline/workload. Mục tiêu xóa
clock offset vài ms còn lại; metric pre-fit clock residual ms theo từng phase,
rate học từ pre, thiếu timestamp là unknown; kèm correctness/route/retrans/RTT.
So với T+H+L và no-redirect cùng engine. Pilot6 run: seq/nosat paper + echo-ID,
N=1 kiểm hồi quy trước screening lặp. Nếu ứng viên tệ hơn thì loại, không sửa
metric hoặc tăng tải để ép kết quả. Nếu có ích, có thể gom cùng T vì cùng mục
đích che dấu vết transport; cách chia ablation cuối chỉ quyết định sau dữ liệu.

Sau audit pilot6 ban đầu dự kiến20 block×26 run; user đã giảm còn8block. Các lượt chạy trên các tình huống nhạy đã
khảo sát (seq/nosat, two/sat, echo seq/nosat) và controls; tất cả vẫn trial phục
vụ lựa chọn. Không trộn vào campaign chính thức sau chốt thiết kế. Saturation
2000PPS giữ nguyên; không thay load để tạo lợi ích cho L.

Pilot6 đã audit hợp lệ: clock giảm residual, không thấy lỗi app/route/repeatedseq,
DAQ6/6known/drop0; N=1 không kết luận hồi quy/hiệu quả cuối. Screening hiện mục tiêu8/cell
với cả6 ứng viên, không nhập lại pilot. Endpoints/quy tắc/CI đã ghi trước đo ở
[screening_protocol.json](../../experiments/exp1/screening_protocol.json), frozen
cùng source. Selection stage là exploratory, independent official sau chốt.

## Điều chỉnh pilot theo user và tiếp tục sau reboot

User chốt6–8lượt đủ sàng lọc; chọn8. Giữ4block hoàn chỉnh trước reboot, thêm
4block r5–r8 tuần tự tại root mới,104run, không chạy song song benchmark.
Source method/workload/rule/resource/image không đổi; scheduler hỗ trợ tiếp tục
và sampling target đổi theo yêu cầu. Manifest cũ/snapshot/raw giữ nguyên.
So sánh paired trong từng block/boot, báo riêngN4 vàN4; không âm thầm gộp raw
hai boot. Partialblock5 cũ giữ tham khảo, không chọn thêm riêng một nhánh.

Tiêu chí chọn: ưu tiên tác động trực tiếp quan sát được ở attacker (fingerprint,
reply-ID, repeated seq/retrans, gián đoạn và timing so matched controls). Module
chỉ tiết kiệmCPU hoặc giảm nhẹ một metric mà không cải thiện đáng kể mục tiêu
đánh lừa thì không ghép vào full cuối. Không cố giữ mọi module đã thử. L và
clock cần qua tiêu chí này; chưa kết luận chọn/bỏ trước khi đủ8lượt.
Official20lượt/cell đủ6tình huống vẫn là phase riêng, sau chọn full và ablation.
