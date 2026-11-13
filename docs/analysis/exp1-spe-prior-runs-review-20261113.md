# Kinh nghiệm lượt cũ dùng cho full Exp1 mã hóa

Rà2026-11-13 theo yêu cầu user. Chỉ đọc index/lessons/findings, README/report
của trial liên quan và đoạn source active để kiểm khả năng áp dụng. Không đọc
archive, không quét/replay PCAP lịch sử, không mở lại trialscript đã thay thế.
Đây là tổng hợp bằng chứng đã ghi, không phải raw re-audit lịch sử.

Tại thời điểm rà, D-H2 đang đo nên source/config/protocol/threshold giữ nguyên.
Nay D-H2/SSH/MQTT đã audit, A đã preflight nhưng chưa qua gate; trạng thái mới
ở [bàn giao](../operation/handover.md), kết luận ở [findings](../findings.md).
Bài học dưới là đánh giá bằng chứng cũ, không thay audit các lượt mới.
Không đổi gate giữa cohort hoặc nhập lượt cũ vào N mới.

## Bằng chứng có thể dùng ngay

| Nguồn | Điều đã ghi nhận | Dùng cho tiến trình hiện tại / giới hạn |
|---|---|---|
| [D-H2 06/11](../../results/trial/exp1_spe/d_pilot_20261106/README.md) | N2: postcutreal0, honey891/885; noDreal888/896; có mixedinflight | Có tiền lệ bind-mount cùngsize ở honey. Chỉ H2/mộtfile/randombytes; collector cũ thiếu attempt/pendingledger nên không chứng minh toàn bộ request đều hoàn tất |
| [F 06/11](../../results/trial/exp1_spe/f_pilot_20261106/README.md), [MSS diagnostic](../../results/trial/exp1_spe/mss_diag_20261106/README.md) | F giữ segmentpublic1448, private saurestore vẫn524; B1 giảmTh | F che dấu vết socketpublic, không sửa toàn kernelbackend. FreshF13/11 đã kiểm lại; không đưa can thiệpMTU/MSS diagnostic vào full mặc định |
| [Proxy 25/10](../../results/trial/exp1_tls/tcp_proxy_20261025/README.md), [comparison 26/10](../../results/trial/exp1_tls/comparison_20261026/README.md) | PrivatePCAP8/8 lượt proxythànhcông: victim hếtpayload, honey cópayload saucut | Audit backend thực sự chuyển, không chỉ noRST/frontendcòntraffic. Có payloadhoney trước eventdone ở một lượt: eventcontroller không phải timestamp chính xác góiđầu sauprivatepathswitch |
| [H2 requestcap 27/10](../../results/trial/exp1_tls/h2_request_cap_20261027/README.md) | Nginx1.18: cap1000 góp phần đóngphiên; 4control có clientexit0/failed0 nhưng started>done | Giữ cap100000 đãkhóa. Reconcile attempted/completed/pending, kiểm toànflow và connectionlifetime; exit0/failed0 không là deliverycomplete |
| [MQTT ordinal](../../results/trial/exp1_tls/mqtt_interval_decomposition_20261027/README.md), [byte-offset](../../results/trial/exp1_tls/mqtt_byte_offsets_20261027/README.md) | Ordinal0/45eligible vìsplit/coalesce; byte-range45/45đủ20s | Không ghép messagei với packeti. Receiverwitness phải đối chiếu messageID/checksum. Prefix20s không chứngminh full58s; snaplen96 không có hashpayload đầyđủ, socketwrite/tapcompletion không là brokerconsume |
| [MQTT NODELAY](../../results/trial/exp1_tls/mqtt_nodelay_20261027/README.md) | Đổi packetization làm alertPSH100 từ14,12s xuống1,15s; chưa chứngminh KS tốt hơn | Khi thêm readrequests/witness, kiểm actualalertflow/ordinal và đủ postwindow. Feeder cũ đã absolute-deadline pacing; không gọi thêm pacing là cải tiến mới |
| [Comparison](../../results/trial/exp1_tls/comparison_20261026/README.md), [headroom](../../results/trial/exp1_tls/headroom_control_20261027/README.md) | FQ từng giảmTh≈2,99%; pinCPU2 tăngRTT≈4,42ms; headroom giảmqueue nhưng không cứuKS | Tránh thử lại tuning như phương án chưa từng làm; chỉ mở diagnostic mới nếu có hypothesis/evidence khác. Không đổi profile/shaping cohort hiện hành |
| [KS rootcause](ks-root-cause-20261030.md), [P6b online](../../results/trial/exp1_tls/p6b_online_20261030/README.md) | Controlnoise/nonstationarity; ngưỡngmonitorcohortcũ báonhầm2/3 ởphiênmới | Không mang thresholdmonitor cũ sang. Không bật automaticrollback để cứu KS. Các gate “mọip>.10” trong reportcũ đã được quyếtđịnh2026-11-12 thay bằng KSdescriptive |

Các số retrans của F/D06/11 dùng wireestimator cũ cần replay trước khi gọi là
byte-overlap/retrans. Highwater đếm cả unseenout-of-order; đínhchính ở
[chẩn đoán12/11](exp1-spe-baseline-diagnosis-20261112.md). Không dùng số cũ
chưa kiểm làm căn cứ chọn module hoặc đổi threshold.

## Hai điểm mới khi áp dụng cho SSH/MQTT/A

Đây là **suy luận từ source/workload**, chưa có lượt suite mới kiểm chứng:

1. **SSH đọc file đảo chiều bulk.** BaselineSSH là upload; analyzer hiện
   [gán SSHclient→server](../../rcd/netexp/analyze_exp1_tls.py). Readfile chủyếu
   server→client. SuiteSSH phải khai báo đúng hướng cho Th/KS/gap, chung mọi
   B1/F/noD/D; không đổi analyzer/metric của B1upload đãfrozen. Nếu dùng nguyên
   mapping cũ sẽ đo request/controlbytes thay nội dung được đọc.
2. **MQTTwitness/A có nhiều flow.** `read_flow` hiện chọn TCPconnection dài nhất
   theo clientport; không bảo đảm đó là publisher/attacker khi thêm subscriber
   hoặc clienthợp lệ. Suite cần định danh flow theo role/IP/port/connectionID,
   không trộn publisher/subscriber hoặc gộp sốflow thành Nlượt.

Rule hiện hành [Snort](../../experiments/exp1/baseline/snort.rules) có SID riêng
cho nguồn10.0.0.3/10.0.0.4, mỗi rule thresholdby_dst/100/60s và flagsPA.
Witness cùngIP có thể gópPSH/ACK vào cùngrule dù khácTCPport; clientlegit chọn
identity phải tách rõ với attacker. SSHdownload đơnthuần có thể thiếu packet
client→server để alert100: cần functionalpreflight bằng PCAP/alert_seq và đủ
window đo, không tự hạ threshold hoặc kéo dài run để ép đạt.

SSH-D còn phải ghi rõ có reopenfile mỗi request hay giữ FD/cache qua cut.
PilotDnginx chỉ chứng minh đườngđọc đã đo; không suy mọi FD/cache của SSH sẽ
tự thay sang honey. Cần requestID/bodyhash qua cùng authenticatedSSHsession,
không dùng upload/dev/null làm chứng cứ đọc đúng nội dung.

## Giới hạn bằng chứng tại thời điểm rà lượt cũ

Trong report cũ đã rà, chưa tìm thấy kết quả chứng minh những mục dưới.
SSH/MQTT/A mới đã đo riêng sau đó, không dùng lượt cũ thay bằng chứng mới:

- D cho SSH đọcfile hoặc MQTTwitness kiểm nội dung message toànphiên.
- A giữ clienthợp lệ cũ ởvictim đồngthời chuyển attacker cũ và phân tuyến
  đúng kết nối mới. Mộtattacker/privatepathglobal không phải ca kiểm này.
- P giảm downtime bằng **CRIUpre-dump** trên cấu hình hiệnhành.

[P4restore30/10](../../results/trial/pipeline/p4_restore_20261030/README.md)
là QEMU/VMsnapshot của **Exp2**, không phải Ppre-dumpCRIUExp1. Chỉ chuyển bài
học chung: đo readiness/phase/downtime cùngscope và kiểm trạngthái/clock;
không dùng mức tăngtốcVM làm kết quả của P. P3managementisolation cũng không
chứng minh A giữ oldlegit; hai yêu cầu khác nhau.

F hiện là relayTCPopaque, không giải mã TLS/SSH; khác ý tưởngC2TLSterminator
trong [improvements cũ](../improvements.md). CRIU đã có ởB1, không tính như
đónggóp mới độc lập. Không tự ghép kiến trúc khác vì trùng ký hiệu module.

## Việc chuyển tiếp

- D-H2 hiện tại: audit ledger/cut/inflight/control theo protocol đãkhóa; giữ
  mọi outcome, không thay gate từ report cũ.
- Trước SSH/MQTT: kiểm hướngbulk, flowrole, trigger, coverage, receiverwitness.
- Trước A/P: khóa mô hình session/serviceownership và estimatorphase/downtime;
  thiếu kếtquả cũ thì pilot mới, không coi đãđạt.
- Trước official: bổ sung IDSDAQ/coverage và backendproof chung. Bài học
  [DAQ/capture](../lessons-learned.md): signalexit0/drop0 hoặcPCAPcount không
  tự chứngminh IDS đã phân tíchđủ; capturetail cũng phải kiểm riêng.

[Suite hiện hành](exp1-spe-application-suite-20261113.md),
[trạng thái/job/việc tay](../operation/handover.md).
