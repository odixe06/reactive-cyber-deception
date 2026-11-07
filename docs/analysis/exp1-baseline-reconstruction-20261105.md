# Baseline Exp1 không mã hóa từ bài báo và code — 2026-11-05

Runtimechốt2026-11-06: userchọnWARNING30choallbranches saukiểmINFOoverhead.
CoreTCPtácgiảnguyênSHA; khai báođâylàruntimelựa chọnkhácdefaultINFOrepo,
cùngbaseline/full/3ablation/control. [Audit/quyếtđịnh](exp1-timeout-diagnosis-20261106.md).

## Kết luận và nguồn

Có thể dựng **baseline tái dựng theo bài báo, dựa trên code tác giả** cho 6
tình huống; chưa thể gọi là bản thực thi gốc đầy đủ hay tái lập chính xác mọi
chi tiết tác giả. Bài xác định kịch bản nhưng thiếu tham số; source chưa có
harness đầy đủ và có hạn chế multi-flow. Không dùng rebuild đã cải tiến làm
baseline rồi gọi đó là nguyên code tác giả.

User chốt bài báo ưu tiên khi xung đột code; mọi phương pháp cùng kịch bản,
workload, ngân sách phần cứng và bộ metric. Quyết định ở [decisions](../decisions.md).

Nguồn đọc trực tiếp: [PDF](../../1-s2.0-S138912862600215X-main.pdf), §3.2 /
Algorithm 1 tr.5–7, §4.1 tr.8, Fig.3 / Listing 1 / §4.2.1 tr.9, §4.2.2 /
Fig.4 tr.9–10. Đã render và xem trực tiếp tr.9–10, gồm Listing 1 vốn là ảnh.
Source khóa tại [commit e4e3eb1](https://github.com/pedrobeltranl/Reacting-through-Deception-TCP-Stealth-Redirection-to-on-demand-Honeypots/tree/e4e3eb16061c59fd780274b41919caefa17def61/mininet-experiment/tcp-migration).
Kiểm source là phân tích tĩnh, chưa phải bằng chứng code nguyên bản chạy thành công.

## Những gì đủ thông tin để dựng

| Thành phần | Nguồn | Baseline theo bài |
|---|---|---|
| Phạm vi | §4.2.1 tr.9 | Chỉ redirection; honey có sẵn, không clone/LLM |
| Topology / danh tính | Fig.3 tr.9 + topology.py | Mininet, OVS, Ryu, Snort; victim/honey cùng IP/MAC; IDS mirror |
| Ca tấn công | §4.2.2 tr.9 | one, two đồng thời, seq (100/200) |
| Điều kiện tải | §4.2.2 tr.10 | Không tải phụ / nhiều nguồn ICMP song song |
| Kích hoạt | Listing 1 tr.9 | count=100, seconds=60, flags=PA, track=by_dst; xử lý xung đột ở dưới |
| Độ dài quan sát | Fig.4 tr.10 | Trục tới 250; dùng 250 request/attacker là quy ước tái dựng, không coi request luôn bằng packet |
| Trễ đường truyền | topology.py, code [12] | Giữ netem 150 ms ở đầu link phía switch; bài không đặc tả |
| Cơ chế TCP cụ thể | tcp_redirection.py + tcp_util.py | SYN honey, ACK, reset victim, replay payload cuối; dịch seq/ack trong controller |
| Metric bài | §4.2.1–2 | IP/MAC, packet size, loss, hop/TTL, latency attacker; CPU/RAM controller |

Baseline không tự thêm prewarm ngoài code, quiescent/buffer mới, giữ/dịch TCP
options, sửa nhịp timestamp hay ICMP offload. Bắt tay honey ngay khi alert đã có
trong source, không coi là đóng góp mới. Algorithm 1 đã mô tả state theo 4-tuple;
việc triển khai state riêng để đáp ứng hai attacker phải phân loại là hoàn thiện
baseline theo bài, không tự nhận là cải tiến mới của phương pháp.

## Xung đột đã xác định

1. **Rule repo so với bài:** source dùng by_src / 5 / 120; Listing 1 dùng
   by_dst / 100 / 60. Ưu tiên bài theo user.
2. **Listing 1 so với ca two:** một SID/by_dst gom traffic cùng victim. Không
   thể mặc định mỗi attacker được alert ở request 100. User yêu cầu thử cả
   rule chung và rule riêng từng attacker/SID, giữ by_dst/100/60; chọn cách sát
   bài hơn, không dùng cách còn lại làm baseline. Giữ raw cách không chọn.
3. **Pacing:** client/server source sleep(2). Với một PA/request và không
   retrans, không đủ 100 request trong 60 s. User chốt gửi request kế ngay sau
   reply và server trả lời ngay; giữ payload gốc. Đây là quy ước workload vì
   bài không công bố pacing, không coi là tối ưu của phương pháp.
4. **Alert lặp:** rule có thể sinh tiếp alert tại 200 kể cả ca one. Bài mô tả
   one một attack và seq hai attack; Algorithm 1 chặn redirect khi đã redirected,
   §4.2.1 cho phép restore khi IDS báo lại. Cần ghi policy theo từng ca; không
   gọi thao tác bỏ alert trong controller là thực thi nguyên bản source.
5. **Multi-flow:** source có bảng theo flow nhưng cờ migration toàn cục, output
   chiều về hardcode port 3, xóa bảng toàn cục khi restore; server accept một
   lần. Hai attacker có thể lỗi do implementation; chỉ được kết luận runtime
   sau thử. Nếu sửa để đạt ca bài mô tả, phải lưu diff và nguồn lý do từng sửa;
   không gộp sửa lỗi demo với cải tiến transport/handover.

## Phần bài không đủ để xác nhận duy nhất

- Số nguồn/rate/kích thước/warm-up ICMP; định nghĩa saturation. Khảo sát tải
  trước, khóa offered load cho mọi nhánh; không tune để khớp CPU/RAM bài.
- Version OS/kernel/Ryu/Snort/OVS/Mininet và phạm vi đo CPU/RAM. Khóa image ID,
  source hash, cpuset/memory; báo process/cgroup/host riêng và mẫu số CPU.
- Cách lấy mẫu latency, số lặp, SD/CI. Ghi RTT request/reply và PCAP, không
  coi số liệu bài là ngưỡng phải đạt. 20 lượt/cell là yêu cầu user.
- 3 ms là mô tả normal; bài không áp ngưỡng đó cho saturated. Không nhập KS
  500 IPI của §4.2.3 thành tiêu chí công bố của nhánh không mã hóa.

## Quy trình chọn rule và baseline

1. **Hiệu chuẩn IDS độc lập:** hai client thật cùng chạy, 250 request mỗi
   client, hai cách rule, 20 cặp đảo thứ tự. Controller rebuild hiện tại chỉ
   ghi alert (`react:false`), không redirect. Mục đích duy nhất: xác nhận rule
   tạo alert ở packet/request nào; không dùng RTT/CPU ở đây làm kết quả baseline.
2. Ghép `alert_seq` với PCAP attacker để xác định đúng request gây alert,
   không tin tuyệt đối counter controller khi alert đến chậm. Mỗi flow kỳ vọng
   lịch 100/200; nếu request bị tách/gộp/retrans phải giữ riêng packet ordinal.
   Khóa tiêu chí trước: khớp lịch/coverage mỗi flow trước, không chọn theo RTT đẹp.
3. Sau hiệu chuẩn, dựng baseline redirection từ source + bản vá tối thiểu có
   giải thích; kiểm endpoint thực sự chuyển, socket/app tiếp tục, scope sửa.
   Chỉ sau bước này mới chốt baseline và ma trận full/ablation.
4. Mọi nhánh redirection dùng cùng workload, rule đã chọn, bộ metric tổng hợp
   (kể cả metric riêng từng ablation), 20 lượt/cell. Pilot chọn cấu hình báo
   riêng với cohort xác nhận sau khi khóa cấu hình.

Hiệu chuẩn đã xong20/arm, chọn rule separate; chi tiết số liệu/receipt chỉ ở
[trial README](../../results/trial/exp1/paper_rule_selection_20261105/README.md).

## Lớp bao implementation cho baseline theo bài

`experiments/exp1/baseline/author_baseline.py` import trực tiếp hai file tác giả
chưa sửa, kiểm SHA256 ở startup. `experiments/exp1/baseline/prepare_source.py` tải
commit pin vào data/cache; `author_source_manifest.json` ghi hash nguồn.
`experiments/exp1/baseline/compose.yaml` mount code; image/controller CPU/RAM không đổi.

- Tách cờ/bảng migration theo 4-tuple (Algorithm1), giữ thân hàm TCP tác giả.
- Chiều reply chọn cổng từ MAC attacker đã học, thay hardcode port3 cho two.
- one/two bỏ qua alert sau lần redirect đầu (Algorithm1); seq chuyển tiếp
  alert thứ hai để thực hiện restore như §4.2.1/code Mininet.
- Dùng Recorder của rebuild chỉ để đo events/process/cgroup, không gọi logic
  forwarding/Flow/Handover/Translator của rebuild.
- Workload chung dùng client đo RTT + server concurrent với payload source;
  không sleep theo quyết định user. Đây là harness để dựng ca bài, không phải
  chạy nguyên hai process client/server source.
- Với tải ICMP, source demo chỉ có TCP/ARP nên adapter bổ sung ordinary ICMP
  L2 PacketOut theo MAC đã học, vẫn từng gói qua controller, không cache/offload.
  Thêm react:false cho control quan sát detector. Hai bổ sung này phục vụ môi
  trường tải và phép đối chứng; không sửa thân TCP migration source.

Không sửa SYN/options/replay/reset/seq/ack của tác giả. Lớp bao có source riêng
để audit; không tuyên bố toàn baseline là code gốc không đổi. Baseline không
tự sửa lỗi transport nhằm làm nó đạt số bài. Pilot trước khi mở20/cell.

Script hiệu chuẩn: `experiments/exp1/calibration/rules.py`.
Rule: `ids/rules/exp1_paper_{shared,separate}.rules`.
Ngân sách chung: `experiments/exp1/compose.common.yaml`; controller CPU2/2GiB,
lab CPU4–7/6GiB, IDS CPU4–7/1GiB. Không cấp CPU3 cho thành phần lab khác;
không bảo đảm host OS không dùng CPU này, không đổi governor/C-state.

Trạng thái chạy nằm ở [handover](../operation/handover.md), raw ở
`results/trial/exp1/paper_rule_selection_20261105/`. Chưa có kết quả redirection
baseline mới, chưa chọn module cải tiến chính thức.
