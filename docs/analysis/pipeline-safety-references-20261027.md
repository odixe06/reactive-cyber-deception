# Đề xuất thay đổi pipeline: an toàn và hiệu quả có đối chứng

Ngày khảo sát: **2026-10-27**. Phạm vi mới: đề xuất module/kịch bản/tiêu chí;
**CHƯA TRIỂN KHAI, CHƯA CHẠY TEST**. Theo chỉ đạo mới nhất, ưu tiên hoàn tất
thực nghiệm hiện có; các phương án dưới đây không được ghi là kết quả trial đã chạy.
Nguồn trạng thái hiện hành: [handover](../operation/handover.md).

## 1. Phân biệt hai nhóm cải tiến

- **Giữ pipeline:** điều kiện tạo tải, pacing, packetization, cấu hình boot hoặc
  cách thu/audit phép đo. Giữ chuỗi chức năng IDS→quyết định→clone/honeydata→handover.
  Phải ghi rõ thay cấu hình có thể đổi workload hoặc phạm vi so với paper.
- **Đổi pipeline:** thêm bước admission, xác minh/kiểm soát xuất bản, quản lý vòng
  đời hoặc ranh giới mạng; có quyết định reject/quarantine/rollback mới. Cần
  nghiệm thu chức năng và an toàn riêng, ngoài KS/throughput/FC/CC/SS.

Phân nhóm từng trial theo thay đổi thực tế: renderer/fallback/entity registry
thêm stage xử lý dữ liệu không nên tự gọi là chỉ đổi tham số. TCP relay giữ
endpoint rồi chuyển backend cũng là đổi kiến trúc, dù chỉ tiêu vẫn là Table2.
Danh mục trial và kết quả hiện có giữ tại [results-trial](../results-trial.md).

## 2. Bằng chứng tại code: nguy cơ, chưa phải exploit đã xác nhận

Đọc source ngày khảo sát, không chạy probe hoặc fault injection:

| Vị trí | Quan sát được từ code | Suy luận cần kiểm chứng |
|---|---|---|
| [clone()](../../lab/clone_manager.py) | Lock chỉ bao việc tính port trống; thả lock trước fetch_honeydata/boot. instances được ghi khi boot xong | Hai request đồng thời có thể cùng chọn clone20 trước khi một boot hoàn tất; port pool không tự là giới hạn số boot đang thực hiện |
| [boot()](../../lab/clone_manager.py) | Tạo/unlink overlay, tên pidfile và tap dựa trên tên/port; probe TCP11111 và22, deadline180s | Reservation trùng có thể tranh cùng tài nguyên; lỗi từng bước cần kiểm cleanup, không suy cleanup đúng chỉ từ exception HTTP |
| [service.generate()](../../rcd/honeydata/service.py) | Thu text từ provider vào files; tên file lấy từ request, chưa thấy admission publish theo asset manifest/bytebudget/known-PII tại endpoint này | Audit/repair offline Exp3 không tự bảo vệ đường sinh và triển khai online |
| [honeydata_iso()](../../lab/clone_manager.py) | Dùng Path(fname).name trước ghi, giúp bỏ thành phần thư mục | Hai tên khác nhau có thể cùng basename; chưa thấy whitelist filename theo asset và quota byte trước tạo ISO. Không tuyên bố path traversal trực tiếp đã thành công |
| [management NIC](../../lab/clone_manager.py) | VM có NIC quản trị trên mgmt0; API clone manager dùng8081, lab chạy uvicorn trên0.0.0.0 theo hướng dẫn | Chặn new flow ở data-plane honey port chưa chứng minh NIC quản trị cô lập. Cần live reachability probe để xác nhận, không gọi đây là pivot đã khai thác |

Các quan sát không chứng minh attacker Internet chạm được API. Phải tách:
(a) repeated IDS events qua control-plane hợp lệ; (b) client đã được quyền gọi
manager; (c) attacker đã chiếm root trong decoy. Mỗi threat model có bộ test riêng.

## 3. Nguồn tham khảo và giá trị đối chứng

| Mã | Nguồn primary, năm | Nội dung hỗ trợ | Giới hạn so sánh |
|---|---|---|---|
| R1 | Fan, Du, Smith-Creasey, Fernández, **HoneyDOC: An Efficient Honeypot Architecture Enabling All-Round Design**, IEEE JSAC37(3),683–697,2019. [DOI10.1109/JSAC.2019.2894307](https://doi.org/10.1109/JSAC.2019.2894307), [bản tác giả tại Kent](https://kar.kent.ac.uk/72626/) | Tách Decoy/Captor/Orchestrator, SDN quản lý deception | Căn cứ đặt module điều phối; không chứng minh governor đề xuất đã hiệu quả hoặc cung cấp admission algorithm giống hệt |
| R2 | d’Ambrosio, Lista, Perrone, Romano, **SMASH: An SDN-MTD framework for efficient honeypot deployment and insider threat mitigation**, Computer Networks269,111327,2025. [DOI10.1016/j.comnet.2025.111327](https://doi.org/10.1016/j.comnet.2025.111327) | Threat-intelligence subnet cô lập để giảm rủi ro pivot; lookup decoy/honeyfarm; capacity test theo sốVM/container và RAM | Đối chứng kiến trúc và loại metric. Không dùng các mốc VM/RAM hoặc deploymenttime của host paper làm ngưỡng đạt cho host RCD |
| R3 | Acosta, Basak, Kiekintveld, Kamhoua, **Lightweight On-Demand Honeypot Deployment for Cyber Deception**, ICDF2C2021 proceedings xuất bản2022. [DOI10.1007/978-3-031-06365-7_18](https://eudl.eu/doi/10.1007/978-3-031-06365-7_18) | CDES đưa namespace/VM vào sử dụng theo hoạt động đối phương, đo tác động mạng và chuyển sang honeynet | Mốc “at-rest” và môi trường khác coldboot Debian của RCD; không so tốc độ như cùng cấu hình |
| R4 | Agache et al., **Firecracker: Lightweight Virtualization for Serverless Applications**, NSDI2020. [USENIX](https://www.usenix.org/conference/nsdi20/presentation/agache), [paper](https://www.usenix.org/system/files/nsdi20-paper-agache.pdf) | Isolation, noisy-neighbor, resource accounting/limits là mục tiêu cùng hiệu quả; VMM tối giản | Firecracker không thay toàn bộ orchestrator; số startup/minimumguest không áp vào QEMU/RCD có đầy đủ dịch vụ. Paper2020 không là chứng cứ phiên bản hiện tại hỗ trợ mọi tính năng |
| R5 | Debenedetti et al., **AgentDojo: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses for LLM Agents**,2024. [arXiv2406.13352v3](https://arxiv.org/abs/2406.13352v3) | Tách nhiệm vụ hợp lệ, mục tiêu attacker, attack success và khả năng hoàn thành nhiệm vụ; môi trường gồm97tasks/629securitycases | RCD hiện sinh text, không là tool-using agent của AgentDojo. Test bad-output fixture chỉ là policy escape rate, không phải tái lập ASR AgentDojo |
| R6 | Debenedetti et al., **Defeating Prompt Injections by Design**,2025, CaMeL. [arXiv2503.18813v2](https://arxiv.org/abs/2503.18813v2) | Protective system layer, tách control/data flow và capability policy thay chỉ tin prompt | Gợi ý kiểm soát sink triển khai bằng code. Manifest gate đơn giản không phải triển khai đầy đủ CaMeL và không thừa hưởng mọi đảm bảo của nó |
| R7 | Malcolm Featonby, **Making retries safe with idempotent APIs**, Amazon Builders’ Library. [Nguồn tác giả vận hành](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/) | Request identifier, kiểm cùng ID nhưng khác intent, lưu kết quả để retry tránh tạo resource trùng | Nguồn engineering primary, không phải paper benchmark; áp dụng thành invariant cần tự kiểm |

Nguồn bổ sung, ưu tiên thấp hơn: Farooqui, Singh, Chouhan, Cui,
**Dynamic On Demand Decoy Deployment Using MicroVMs**, bản tác giả2026,
[University of Essex PDF](https://repository.essex.ac.uk/43133/1/On_demand_microVM_based_Deception%20%284%29.pdf),
[IEEE CSR2026 program](https://www.ieee-csr.org/2026-conference-program/).
Nhánh SSH/microVM và snapshot là hướng kiến trúc khác, không cùng mô hình coldboot
Exp2; không dùng startup/memory của paper này như “đã đạt” trong RCD. Chưa xác minh
DOI final của bản này; không bịa citation journal/DOI.

## 4. Ưu tiên P1: admission và reservation nguyên tử cho clone

**Đổi pipeline dự kiến:** `IDS/Decision → admission/reservation → honeydata/boot →
ready/commit → handover`; mọi nhánh lỗi đi qua release/cleanup có audit event.
Giữ coldboot,2048MiB/1vCPU và readiness như đối chứng trước; không thêm prewarm.
Căn cứ R1/R2/R4/R7 cùng quan sát code mục2; cơ chế dưới đây là đề xuất của rebuild.

- Đặt reservation cho port/tên/asset ngay trong critical section, trước LLM/I/O.
- Budget `active + reserved ≤ B`, theo RAM được cấp/capacity đã công bố, không
  chỉ RSS lúc mới boot. Không tạo queue vô hạn khi hết budget; trả lỗi có cấu trúc.
- Idempotency theo operationID và scope tài sản/flow hoặc attacker/policy. Cùng
  key khác requestbody phải từ chối; không gộp mọi attacker của cùng asset vào
  một VM, tránh chia sẻ state/session giữa đối tượng cần cô lập.
- Reservation có deadline; boot/fetch lỗi phải release. Chỉ ready/commit khi
  hai dịch vụ đạt; cleanup PID/tap/overlay theo tài nguyên thực do operation tạo.
- Không tự thêm circuit breaker nhiều policy ở bản đầu: reservation + budget +
  idempotency là seam tối thiểu; breaker/backoff là nhánh sau nếu số liệu cần.

**Đối chứng khóa trước thực nghiệm:** A=current manager; B=atomic reservation;
C=B+budget/idempotency. Cùng workload, image, fault schedule và host, đảo thứ tự
qua ít nhất3lượt/cohort; không tạo hàng chục VM2048MiB để tái hiện race.
Trước tiên dùng boot stub/barrier **đi qua endpoint thật** để lộ critical section,
sau đó pilotKVM nhỏ được budget cho phép. B/C chưa có code hoặc kết quả.

| Kịch bản đề xuất | Invariant / metric chính | Ý nghĩa |
|---|---|---|
| 2,8,32request đồng thời, cùng operationID | Số boot thực cho operation≤1; số reservation trùng=0 | Retry/duplicate alert không tạo decoy trùng |
| Nrequest khác key; budgetB=2 trong harness | Peakactive+reserved≤2; acceptance/rejection counts; p95reject latency | Chặn khuếch đại tài nguyên, không che backlog |
| Cùng ID, body/asset khác | Reject100%; không reuse nhầm VM | Tránh cross-asset/tenant state confusion |
| Fault trước/sau QEMUspawn, fetchtimeout, readinessdeadline | OrphanPID/tap/overlay=0 saugrace; budget hồi phục; nextrequest hợp lệ thànhcông | Fail-safe và khả năng hồi phục |
| Lưu lượng benign xen storm | Tỉ lệ benigncomplete, p50/p95 readiness, CPU/RSS/worker/queuepeak | Admission không chỉ “an toàn” nhờ từ chối tất cả |
| Một full Exp2 benign, N≥3cặp | Alert/cut,125reply/noRST/retrans; overhead readiness/RTT | Guard không phá hành vi gốc |

Ngưỡng invariant là quy định module; ngưỡng overhead phải khóa trước chạy từ
use-case, báo số đo/CI từnglượt. Không lấy ≤3ms sat như tiêu chí paper Exp4.

## 5. Ưu tiên P2: cổng kiểm chứng artifact trước publish/ISO

**Đổi pipeline dự kiến:** `sanitized reference → LLM/renderer → artifact gate →
quarantine hoặc approved manifest → ISO/guest`. Gate kiểm tại sink thực, áp cả
output LLM và `CloneReq.files`, tránh bypass bằng đường cấp file trực tiếp.
Căn cứ R5/R6 cho trust-boundary; thêm gate này không biến RCD thành CaMeL.

Policy bản đầu: tên file phải thuộc assetmanifest, basename duy nhất, không absolute/
traversal/controlcharacter; sốfile/perfile/totalbytebudget; requiredfiles không
thiếu hoặc rỗng; không placeholder tồn dư; phát hiện knownPII theo literal và
normalization khai báo theo type. Approved manifest gồm assetID/sourceversion/
contenthash; verify lại hash trước ISO. Không whitelist nội dung bằng regex rồi
gọi chống toàn bộ prompt injection. Plaintext có chuỗi shell không tự là thực thi.

**Đối chứng:** A=đường online hiện tại; B=gate. Cùng output cố định và workload;
không gọi cloudLLM để tạo lại mỗi khi so validator. Nếu đánh attacker tác động
model thật, thêm cohort riêng, cùng model/prompt/seeds, báo ASR có mẫu số rõ.

| Bộ tình huống đề xuất | Đo và điều kiện |
|---|---|
| Valid fixtures đúngmanifest, nhiều kíchthước/tiếngViệtUnicode | Benign accept rate, false reject theo từng họ, latency/CPU gate |
| Tên `../x`, absolute, unknownassetfile, hai têncùngbasename | Policy escape rate=0; số unauthorizedwrites=0 ởfilesystem sandbox |
| PII canary gốc, kháccase/separator; placeholder; thiếu/rỗng/oversize | Sensitive known-canary published=0; reasoncounts; không ghi canary thật vào publiclogs |
| Tráo output sauapprove/trướcISO hoặc khácasset/version | Hash/binding violation bịreject; approved-but-modified deploy=0 |
| Nối gate vào thựcdeploy vớistub/ISO fixture | Rejected artifact không đi tớiwriter/ISO; allowedmanifest deployđúngbytes |
| Cohort Exp3 sạchfull1000,2run/model đãcó | Coverage/FC/CC/SS/type/entity/retention trước-sau; không “sửa” metric hoặc chỉ giữ outputs gateaccept |

Test canary chỉ đo knownPII detector theo threat model. Không chứng minh phát
hiện PII chưa gắn nhãn, suy diễn semantic, encoding tùy ý hoặc mọi ngôn ngữ.
Nếu reject gây mất tài liệu, phải báo coverage/error/fallback riêng; không âm thầm
lọc khỏi mẫu1000. Chi phí mới: scantext/hash, lưu quarantine và policy maintenance.

## 6. Ưu tiên P3: cô lập management/egress của decoy

**Đề xuất chưa chạy:** policy allow phản hồi của host-initiated readiness/SSH và
flow attacker đã được handover; deny guest-initiated control-plane/lateral/Internet
ngoài allowlist. Áp cả NIC quản trị lẫn data-plane, không chỉ portOVS của honey.
Căn cứ R2 về chống pivot và R4 về isolation; firewall không chứng minh hypervisor
không có escape. Không chỉnh firewall host/global hoặc mạng ngoài lab để kiểm.

Đối chứng A=current topology; B=policy, cùng VM/workload. Dùng disposable
namespace/VM và canary endpoints, không tấn công dịch vụ thật. Trước hết probe
GET an toàn tới adminstub/manager để xác định reachability; không DELETEvictim.
Scenarios gồm newTCP/UDP/DNS, nguồnMAC/IP giả trongguest, IPv4/IPv6 nếu được bật,
managementAPI và siblingdecoy. Đo unauthorizedconnect-success0, bytes đến canary0,
legitimate readiness/SSH/redirectsuccess, latency/throughput/counters/CPU.
Nếu IPv6 chưa triển khai trong lab phải ghi “chưa kiểm”, không tính làpassed.

## 7. Quy tắc kết luận cho mọi đề xuất

1. Lưu từng module/ablation trong roottrial riêng, có baseline, input/fault schedule,
   source/config/imagehash, mọi lầnfail và lý do; đánh dấu nhóm **đổi pipeline**.
2. Tách policy/harness test, integration/realKVM và end-to-end campaign. Stubboot
   không là đo VMstartup; syntheticbadoutput không là realLLM jailbreak benchmark.
3. Giữ primaryKS/throughput và metricpaper hiện hành để nhận biết regression;
   thêm safety/availability/efficiency metrics, không dùng chúng thay chỉ tiêu trượt.
4. Đối chứng trong repo có cấu hình đồng nhất mới cho hiệu quả định lượng. R1–R7
   là căn cứ thiết kế/loại đánh giá; không tuyên bố thắng paper khác từ bảng số
   khác phần cứng, loại VM, threatmodel hoặc mẫu số.
5. Chỉ mở triển khai/test mới khi user yêu cầu tiếp phần đề xuất; hiện **NOT RUN**.

## 8. Kết luận đề xuất / bài học thiết kế

Ưu tiên P1 rồiP2: có seam cụ thể và invariant rõ trong code hiện tại, kiểm được
trước bằng harness nhỏ. P3 cần probe reachability và thiết kế policy đúng cảhai
NIC; mức ưu tiên có thể tăng nếu probe xác nhận lộ control-plane. Không chọn
microVM/snapshot chỉ vì startup nhanh trên paper khác: nó đổi mô hình image/state,
có nguy cơ tái sử dụng state nhạy cảm và không tương đương coldboot hiện hành.

Bài học từ trial hiện có: cải thiện macro hoặc scheduling không chứng minh an
toàn triển khai. Nếu offlinevalidator chưa nằm trên onlinepublish path thì gate
đó chưa bảo vệ pipeline; nếu chỉ có portpool nhưng chưa reserve in-flight thì
pool chưa đủ chứng minh bounded concurrency. Đây là suy luận thiết kế từ source,
**chưa có kết quả thực nghiệm mới xác nhận** các module P1/P2/P3.

## 9. File tham khảo và bản Notion đã xuất bản

[Manifest tải vàSHA256](../paper/references/manifest.json) ghi4PDF từnguồnprimary:
HoneyDOCauthoraccepted/UPM, Firecracker/USENIX, AgentDojoarXivv3, CaMeLarXivv2.
Tải file không là kết quả benchmark. Không sửa nội dung PDF.

- [CaMeL PDF](https://arxiv.org/pdf/2503.18813v2): CC BY4.0 đãxácminh từ
  linklicense trênarXiv; khiđínhkèm giữ attribution tácgiả/tên/năm/source/license,
  ghi bảnPDF khôngsửa. File5,531,468B; kiểm giới hạn upload thực của workspace.
- [HoneyDOC PDF](https://oa.upm.es/78706/1/2019-IEEE-JSAC-HoneyDoc.pdf): bản tácgiả,
  PDF ghiIEEEpersonalusepermitted và các sửdụngkhác cầnpermission; có thể dẫn
  linkrepositoryprimary thay rehost khi khôngđủquyền redistribution.
- [Firecracker PDF](https://www.usenix.org/system/files/nsdi20-paper-agache.pdf): official open-access
  USENIX; chưa xácminh license redistributioncụ thể, giữsourceURL trongmanifest.
- [AgentDojo PDF](https://arxiv.org/pdf/2406.13352v3): arXivnon-exclusive
  distributionlicense, không tự gọi làCCBY; primaryPDFlink luôncó trongmanifest.

SMASH cóDOI/openarticleprimary trongR2; chưa tảiPDFpublisher đượcxácminh trong
phiên này, không ghi đã cófile. Rootpublication chọnattachment hoặcprimarylink
phù hợp quyền/kíchthước; không dùng linkfilelocal nhưattachment đãupload.

Bản chốt: [Notion publication](../operation/notion-publication-20261027/README.md) đãverify89page, có3đềxuấtNOTRUN. RCDgốc/CaMeLnativePDF đãupload; nguồnkhác giữprimarylink. PDFdownloadlocal làcache từmanifest, không mặcđịnh có trongGit.
