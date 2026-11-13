# Suite ứng dụng Exp1 mã hóa — ngoài B1/120

User2026-11-13 chốt: D kiểm H2+SSH đọcfile; MQTT có receiverwitness kiểm nhận
đủ/đúngmessage. A phải kiểm attacker/clienthợp lệ cả phiên cũ và kết nối mới.
[Quyết định](../decisions.md), [rà module/metric](exp1-spe-full-review-20261113.md).
Giữ B1/120/h2load nguyên; suite mới báo riêng, không nhập N hoặc so trực tiếp
throughput giữa hai workload khácclient.

## H2: collector và bằng chứng

[Client](../../experiments/exp1_spe/h2_content_client.py) dùng mộtTLS/H2connection,
16stream nhưpilotD trước. MỗiHEADERS queued ghi `content.requests.csv` vàflush;
mỗi stream có đúngmột terminalrow trong `content.csv`, kể cảEOF/reset/GOAWAY/
transportexception/deadline. SIGKILL có thể mấtterminalrow nhưng attemptledger
còn, analyzer đếm missing. Không tạo synthetic stream0 để đại diện nhiều request
thấtbại. Giữ thờiđiểm request banđầu và partialsize/hash khi fail.

`t_request` là thờiđiểm queueHEADERS trướcsocketwrite, không phải serverreceive.
Vì vậy requestqueued sauhandover_done sẽ được gửi saucut; không suy thờiđiểm
receive từ timestampclient. Bằngchứng H2streamIDs/cùngsocket là protocolstate,
không chứngminh phiên xác thực/nghiệpvụ; TLSverify vẫn tắt trong lab như trước.

[Analyzer mới](../../experiments/exp1_spe/content.py) đối chiếu multisetstreamID:

- missing=sum(max(attemptcount−terminalcount,0)); unexpected đối chiều ngược.
- duplicate=sum(count−1) theo từngledger; requesttimestamp phải khớp.
- `before`: request vàcompletion trướccut; `inflight`: requesttrướccut,
  completionsaucut; `after`: requestqueued từcut; `uncut`: không cóhandover.
- Body phân real/honey/other bằngSHA256 vàfailed bằngstatus; mixedinflight
  được báo riêng. N/A/cutthiếu không thành postcutsuccess.

Mọi control/B1/F/F+D dùng cùngclient,ledger vàanalyzer. B1wrapperchỉđổi
measurementclient, không đổiCRIU/topologybaseline:
[wrapper](../../lab/exp1_spe_content_b1.py). Không dùng clientmới sửa kết quảB1cũ.

## Pilot D-H2 đã khóa

[Protocol](../../experiments/exp1_spe/pilot_d_h2_protocol.json),
[launcher](../../experiments/exp1_spe/pilot_d_h2_campaign.py).
2rep×B1/F/F+D×redirect/control=12freshtrial, H2only giaiđoạnđầu.
Branch/arm randomseed2026111302, owncontrol liềnkề. F+D chỉ thêm pre-mounted
same-size honeyblob tronghoney mountnamespace; không thêm bước tronghandover.
ControlF+D vẫn phục vụreal tại victim, vì không chuyển namespace.

60s/H2stream16/body262144/duplex/requestcap100000, image/resource/rule/WARNING30/
3,6GHz/guards giữ. Không MSS/MTU/queue hoặc KS tuning. `h2==4.1.0` thêm vào
condaenvironment để chạy test cùngversiontop-level như labimage; imagekhôngrebuild.

CandidateD phảiđạt: transport/performancechecksF đãkhóa; appledgerkhớp/không
failed/đủsize; realtrướccut>0; honeycho postcutrequest>0; postcutreal/other/failed0.
B1/FnoD phải córealpostcut vàledgerhợp lệ, mọicontrol chỉreal vàledgerđủ.
Dagentwall≤medianFnoDwall+10ms, cùngestimator/scope. N2khôngofficial; KS mô tả,
empiricalpN/A. Gatefail vẫn giữ outcome; không retryđếnpass.

Appclient thànhcông có thể để `client.log` rỗng; launcher yêu cầu filecótồn tại,
không nhầm rỗng với harnessfailure. Missingappoutput là outcomeN/A/fail, không
lọc cohort. Guard/harnessanomaly dừng, nguyêncurrentrepnotadmitted,rawtạichỗ.

## Các bước vẫn phải làm

1. D-H2 đãauditPASS: [report/giớihạn](../../results/trial/exp1_spe/d_h2_kernel43_3600_20261113/AUDITED_REPORT.md);
   giữứngviênH2/N2, khôngsuygiao thức khác.
2. SSH đã có readrequestID/hash qua cùng SSH-in-TLSsession; B1/F/noD/D cùng
   ca, ghi đủ attempts/pending/EOF, không dùng upload `/dev/null` để chứng minh
   nội dung đọc. [SSHsuite/preflight2 trước pilot12](exp1-spe-ssh-suite-20261113.md);
   [pilot12 audit](../../results/trial/exp1_spe/ssh_content_pilot_kernel43_3600_20261113/AUDITED_REPORT.md):
   function6/6, D nội dung đúng2/2 nhưng candidate0/2 do absolute RTT.
3. MQTT: gắnID/checksum vào message và subscriberwitness/ledger cùng nhánh;
   QoS0 không tự cho deliveryguarantee. Không gọi messagechanged là D nếu
   workload chỉ publish và không có nội dung honey phía client nhận.
   [Suite/protocol witness mới](exp1-spe-mqtt-witness-20261113.md): cùng connection
   subscribe/publish, đủ8700message, giữ TCP1883 baseline; không claim TLS.
   [pilot8 audit](../../results/trial/exp1_spe/mqtt_witness_pilot_kernel43_3600_20261113/AUDITED_REPORT.md):
   function/candidate4/4, B1/F đều nhận đủ; không delivery gain riêng F.
4. A: đã chốt IP nguồn và triển khai tách service/sessionownership; preflight4
   SSH có endpoint/state đúng nhưng globalrelaygate/performance fail.
   [Suite A/report/bước tiếp](exp1-spe-a-isolation-20261113.md). Chưa mở pilot8;
   không xem privatepathglobal F cũ là A hoặc suy H2/MQTT đã đạt.
5. P sauA: đo appcompletiongap/phase cùngđịnhnghĩa, báo overhead/giới hạn.

Validationcollector: realH2peer trongmemory kiểm EOF/partial/reset/GOAWAY/
brokenpipe/deadline/success; analyzer giữ missing/duplicate/unknown/crosscut.
Toànrepo354testsPASS trước pilotH2. [Trạng thái/job](../operation/handover.md).

[Rà lượt cũ](exp1-spe-prior-runs-review-20261113.md): trước SSH/MQTT phải kiểm
hướngbulk, flowrole và trigger; không dùng analyzerSSHupload nguyênxi cho
readfile, không dùng longestconnection để mặc định chọn publisher khi có witness.
