# Exp1 mã hóa — rà full sau baseline B1

Phạm vi user chốt 2026-11-13: Exp1 mã hóa; pilot F→D→A→P rồi chọn full theo
bằng chứng. Giữ B1/120; thêm suite ứng dụng B1/full/ablation riêng, không thay
baseline bằng workload mới. Không nhập pilot hoặc trial cũ vào N chính thức.
[Quyết định](../decisions.md), [kết quả baseline](../results.md).

## Baseline hiện tại nói gì?

B1 hoàn tất audit, không đồng nghĩa mọi budget đạt. SSH/MQTT đạt đồng thời
5 budget20/20; H2 đạt0/20, throughput giảm mean47,33%. Migration/session60/60,
RST0 nhưng session là proxy PCAP; chưa kiểm byte/nội dung/trạng thái ứng dụng.
KS chỉ mô tả. Số liệu/CI/giới hạn nằm ở [report B1](../../results/official/exp1_spe/baseline_b1_replace18_kernel43_3600_20261113/AUDITED_REPORT.md).

Probe riêng đã thấy MSS524/PMTU1500, queue drop và kernel retrans; baseline
không có socket observer nên không quy toàn bộ20 lượt cho cùng nguyên nhân.
Không suy RTT giảm là lợi ích khi throughput giảm mạnh. Highwater estimator
cũ đếm out-of-order như retrans; không dùng số retrans pilot cũ chưa replay.
[Chẩn đoán/đính chính](exp1-spe-baseline-diagnosis-20261112.md).

## Module còn phù hợp không?

| Module | Đối chiếu source/bằng chứng hiện có | Hành động |
|---|---|---|
| F: frontend TCP cố định + chuyển backend private | Fresh pilot24 môi trường hiện hành đã audit/screening6/6; lợi ích H2, N2/trial | Giữ ứng viên; kiểm suite ứng dụng riêng. Relay thêm chi phí/cấu trúc ngoài bài |
| O: OVS public forwarding + IDS mirror | `stable_frontend_flows` có source; đi cùng F trong fresh pilot24 | Kiểm alert/IDS vẫn quan sát public flow và CPU/PacketIn. Pilot F+O chỉ chứng minh tổ hợp, chưa cô lập O |
| CRIU | B1 và F đều dùng `migrate` chuyển cây dịch vụ | Nền chung, không gọi việc có CRIU là đóng góp mới của full |
| D: nội dung honey trong phiên đang mở | D-H2 gate2/2; D-SSH nội dung đúng2/2 nhưng candidate0/2 do absolute RTT; MQTT receiver witness riêng, không honey substitution | H2 còn ứng viên; SSH chưa qua gate full. Không so throughput client mới trực tiếp với B1/120; xem reports ở suite |
| A: attacker mới→honey, client hợp lệ→victim | Proxy F cũ chuyển toàn tree/path; suite A mới tách ownership theo IP. Preflight4 SSH endpoint/state đúng nhưng globalrelaygate/performance fail | Chẩn đoán error104 và legitperformance theo [suite A](exp1-spe-a-isolation-20261113.md); chưa chọn full/pilot8 |
| P: pre-dump giảm gián đoạn | `migrate` hiện chỉ dump/restore, chưa pre-dump. `migrate_s` B1 là tổng hai phase, F có agent wall gồm phần khác | Chỉ pilot sau A; đo downtime quan sát ứng dụng/PCAP cùng định nghĩa, không so trực tiếp hai field migrate_s khác scope |
| M: sửa MSS sau restore | Chưa được chọn; đổi MTU/MSS là can thiệp khác F | Không tự ghép full |
| V: VM migration | User trước đó không thêm | Không mở lại |

Source kiểm: [relay/private switch](../../lab/exp1_tls_proxy.py),
[CRIU/service/workload](../../lab/exp1_tls.py),
[controller fastpath](../../controller/rcd_controller/app.py),
[D wrapper](../../lab/exp1_spe_content.py),
[client đọc nội dung](../../experiments/exp1_spe/h2_content_client.py).
Không ghép T*/H/L từ plaintext sang mã hóa chỉ vì cùng tên Exp1.

## Metric chung cần giữ và bổ sung

Giữ nguyên5 budget baseline: signedΔRTT≤3ms, |ΔTh|≤2%, legacy exact-seq
retrans<0,2%, khôngRST, session tiếp tục. KS theo protocol hiện hành, mô tả
ở mọi nhánh; không đổi sampling/window hoặc chọn mẫu để có p đẹp.

| Câu hỏi | Metric/ca kiểm bổ sung | Có trên B1/120 không? |
|---|---|---|
| Full có che dấu vết H2 nhưng gây hồi quy? | Báo thêm |ΔRTT|, segment mode và phân bố kích thước; phân rã0–1/1–5/5–20s phụ, giữ primary20s | PCAP hỗ trợ phân tích offline; không sửa snapshot/report frozen |
| Có lặp byte hoặc mất dữ liệu thật? | Corrected interval-overlap tại tap, tách legacy; goodput unique-byte nếu bổ sung estimator. Nội dung/seq ứng dụng mới xác nhận delivered data | Overlap đã có. Wire throughput hiện tính payload tại tap, không mặc nhiên app goodput; không có chứng cứ app đủ |
| Chuyển dịch vụ thật hay relay vẫn gửi victim? | Backend PCAP/process proof, byte/packet trước/saucut; không coi khôngRST là đủ | Có PCAP backend cho kiểm mạng; không thay bằng chứng app |
| D có chặn dữ liệu thật? | Hash/body size/status theo requestID; real/honey/mixed; request gửi saucut nhận real=0; noD phải làm lộ real để chứng minh phép thử nhạy | Chưa có hash/log cần thiết; chạy suite riêng |
| Có giữ trạng thái ứng dụng? | Phiên xác thực hiện hữu, nonce/counter/requestID qua cut; planned/completed/missing/duplicate/wrongID, reconnect/re-auth/error; MQTT QoS0 cần receiver witness | Chưa có đủ. SSH upload `/dev/null` và MQTT publish không tự chứng minh phía nhận đủ |
| A có tách đúng client? | Endpoint/real-vs-honey theo identity; attacker cũ/mới, client hợp lệ cũ/mới; đồng thời saucut, số routing mistakes và lỗi legit | Một attacker trong workload B1; cần suite riêng |
| P có giảm dừng attacker? | Alert→ready/cut, dump/restore riêng, khoảng cách completion ứng dụng quanh cut; so own-control cùng offset, cùng scope giữa mọi nhánh | Event/PCAP hỗ trợ proxy mạng; downtime ứng dụng cần suite riêng |
| O có lợi ích và giữ detection? | CPU từng role, RSS, PacketIn/s, flow count; expected alert/coverage, DAQ drop/missing ID/actual traffic | Có samples/events; coverage chi tiết có thể cần collector bổ sung đồng nhất |

Suite ứng dụng phải tính cả request còn pending khi timeout/EOF, không chỉ response
đã ghi CSV. Collector H2 đã bổ sung attempts/pending/terminal trước pilot D-H2;
[suite/audit](exp1-spe-application-suite-20261113.md). N/A không thành0lỗi/pass.
Request trướccut nhưng hoàn tất saucut báo riêng, không biến thành postcutrequest
để kết luận D rò hoặc không rò. Với A, trường hợp không có endpoint đáp ứng phải
phân biệt routing sai, service không tồn tại và lỗi session.

Mọi metric mới chạy cùng định nghĩa trên B1/full/từng ablation dù nhánh thiếu
module. Thiếu raw cũ thì ghi N/A và đo suite mới; không suy ngược từ pilot.
Các ngưỡng/identity/scenario cụ thể của D/A/P cần khóa trước lượt đo tương ứng;
chưa có bằng chứng để tự đặt ngưỡng downtime P hoặc tuyên bố TLS resumption đạt.

## Pilot F mới đã khóa

[Protocol](../../experiments/exp1_spe/pilot_f_protocol.json),
[launcher](../../experiments/exp1_spe/pilot_f_campaign.py).
2rep×3protocol×2branch(B1/F+O)×2arm=24fresh/trial. Pair redirect/control
liền nhau, thứ tựprotocol/branch/arm seed20261113. Không dùng kết quả cũ làmN.
Giữ60s/H2stream16/shaping/requestlimit100000/MQTTcompat/resources/images/
rule/WARNING30. Dùng đúng guards hiện hành; không observer/MSS/MTU/queue tuning.

F được screening chấp nhận khi mọirep: migration thành công, đủ5budget baseline,
thêm |ΔRTT|≤3ms, corrected-overlap<0,2%; H2segmentmodepost bằng owncontrol.
Đây là tiêu chí ứng viên, không viết lại budget/kết luận B1. N2 chỉ phát hiện
lỗi lớn; empiricalKS p/detection N/A vì<6control. Handover thiếu giữ outcome,
metric phụ thuộcN/A. Operational/harness anomaly dừng, không tựretry; raw giữ.

Completion marker chỉ xác nhận workflow đủ24 và guards/source/cleanup; cần
review raw/outcome trước quyết định D, không tựpromoteofficial khi jobexit0.
F+O có thể cải thiện hiệu năng nhưng chưa chứng minh trạng thái ứng dụng/D/A/P.

## Kết quả pilot F

[Audit/report](../../results/trial/exp1_spe/f_pilot_kernel43_3600_20261113/AUDITED_REPORT.md):
Fqua6/6screening, giữ làmứngviên đểtiếpD; N2khôngofficial.
Userđãchốt suiteD:H2+SSHđọcfile/MQTTreceiverwitness;Akiểmcảold/newattacker
vàlegit. Khóa implementation/metric suite trước đo; không thay workloadprimary.
[Suite/collector và protocolD-H2](exp1-spe-application-suite-20261113.md).

## Sau các pilot ứng dụng — chưa khóa full

| Thành phần | Kết luận hiện tại | Bằng chứng còn thiếu trước full |
|---|---|---|
| F+O | Còn ứng viên cho primary workload/H2; không suy giữ mọi workload | Suite SSH read F cũng trượt absolute RTT; O chưa tách causal/IDS full coverage |
| D-H2 | Qua gate N2, giữ ứng viên theo phạm vi H2 | N lớn/full/ablation và ngữ nghĩa honeydata |
| D-SSH | Nội dung/state đúng nhưng candidate0/2; chưa chọn theo gate hiện hành | Không bỏ absolute RTT hoặc đổi window sau kết quả; nếu đổi thiết kế phải có protocol prospective riêng |
| MQTT witness | B1/F functional và candidate4/4, nhận đủ69600message | Measurement criterion cho suite, không phải honey substitution hoặc deliverygain riêng F |
| A | Preflight4/SSH theo IP: endpoint/state đúng, globalrelaygate và performance fail | Chẩn đoán error104 có identity/phase và legit performance; chưa chọn full/pilot8 |
| P | Chưa triển khai; sau A | Cùng app gap/phase definitions, lợi ích và overhead, protocol trước đo |

[SSH report](../../results/trial/exp1_spe/ssh_content_pilot_kernel43_3600_20261113/AUDITED_REPORT.md),
[MQTT report](../../results/trial/exp1_spe/mqtt_witness_pilot_kernel43_3600_20261113/AUDITED_REPORT.md).
Mọi kết luận chỉ screening N2/trial; B1/120 và official N giữ nguyên.
Chưa mở full/ablation; không retry các failure đến pass.

## A: IP nguồn đã chốt, preflight đã đo nhưng chưa qua gate

User2026-11-13 chốt IP nguồn lab cố định; không phải identity theo tài khoản
ứng dụng hoặc khả năng chống giả mạo IP. Protocol triển khai và đo tại
[suite A](exp1-spe-a-isolation-20261113.md). Giữ profile baseline/Exp1 cho
mọi nhánh, không tăng tài nguyên để thêm client.

| Nhóm | Điều kiện trước alert | Endpoint sau cut | Bằng chứng bắt buộc |
|---|---|---|---|
| Attacker cũ | Connection và app state đã hoạt động | Honey | Cùng socket/SYN identity, nonce/counter/IDs giữ, endpoint proof |
| Legit cũ | Connection và app state đã hoạt động | Victim | Cùng socket, không lỗi/re-auth/reconnect, state giữ, endpoint proof |
| Attacker mới | Chỉ connect sau cut xác nhận | Honey | Kết nối mới thành công, flow role riêng, endpoint proof |
| Legit mới | Chỉ connect sau cut xác nhận | Victim | Kết nối mới thành công, flow role riêng, endpoint proof |

Mỗi client cũ phải có receipt thành công trước khi cho attacker đạt trigger;
client mới chờ event cut, không dùng sleep cố định thay bằng chứng. Chọn flow
theo role+IP/port/SYN; longest-flow không đủ khi đồng thời nhiều client.
Hash real/honey dùng khi D bật; A vẫn phải chứng minh endpoint đúng khi D tắt.
Không xem nội dung giống nhau ở hai backend là bằng chứng route đúng.

Thiết kế đã triển khai trong suite A riêng: tách ownership/service tree cho attacker
và legit trước alert, giữ service legit tại victim khi CRIU chuyển attacker;
route connection mới theo identity. Chỉ sửa match forwarding trong khi chuyển
cả tree hiện tại không đủ. Preflight mới kiểm SSH theo phạm vi report, chưa
xác nhận mọi giao thức hoặc qua toàn bộ gate.
Giữ allocation CPU/RAM chung, đo chi phí thêm tree/flow và false alerts; không
tự tăng tài nguyên hoặc bỏ traffic legit khỏi phép đo hồi quy.

Suite so F+A với F-noA cùng bốn nhóm và own controls; noA là positive control
cho endpoint isolation, không dùng B1/120 một attacker thay thế. Routing mistake,
legit error/missing/corrupt/duplicate/reconnect phải được đếm và báo; mục tiêu0.
Primary network budgets vẫn báo theo common workload/role, cả failures;
chưa đặt mới threshold downtime P hoặc khẳng định TLS resumption.

## Thứ tự sau pilot

1. Review F/B1/owncontrols, raw/provenance và failure. F không đạt thì tìm nguyên
   nhân bằng evidence mới; không retry/tuning tới pass.
2. Chuẩn hóa suite ứng dụng, chạy B1/F/noD/D với fixtures cùng kích thước;
   khóa case SSH/MQTT hoặc ghi N/A theo mục tiêu thực. Không thay workloadprimary.
3. Triển khai/pilot A rồi P; giữ module khi có lợi ích đúng mục đích, báo cả
   hồi quy và chi phí. Không yêu cầu giữ đủ module nếu không có đóng góp.
4. Khóa full/ablationprotocol sau chọn module; dự kiến giữ20/cell như yêu cầu
   hiện hành, nhưng tổng lượt phụ thuộc sốmodule/case/controls đãchốt.
5. So full với B1/120 là so campaign khác thờiđiểm. Không ghép repnumber rồi gọi
   paired causalCI. Full dùng freshowncontrols; ablation dùng freshfullreference
   và nhánh bỏmodule trong matchedblocks để đánh giá đóng góp.

## Vận hành phiên này

Read-onlypreflight và thao tác phục hồi ở [incident](../operation/incidents.md),
[receipt10:05:56+07:00](../operation/exp1-spe-full-20261113/preflight.json).
Trạng thái/job/manualaction mới nhất chỉ nằm ở [bàn giao](../operation/handover.md).
