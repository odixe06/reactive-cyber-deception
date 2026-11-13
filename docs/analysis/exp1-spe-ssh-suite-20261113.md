# Suite SSH đọc file — preflight trước pilot D

User đã chốt SSH đọcfile bên cạnh D-H2 và MQTTreceiverwitness. Giữ B1upload/120
nguyên; suite mới dùng client/workload/metric riêng, chung B1/F/F+D và controls.
[Bài học hướngbulk/flow/trigger](exp1-spe-prior-runs-review-20261113.md).

## Cơ chế và ca kiểm

[Service](../../experiments/exp1_spe/ssh_content_service.py) chạy qua một
authenticatedSSHexecchannel bên trong TLS như baseline. Mỗi request chứa
ID+nonce, service tăng counter trong memory, reopen cùng `blob.bin`, trả
ID/nonce/counter/size+body. Counter phải tiếp tục qua CRIU; không mở lại SSH
hoặc khởi động process mới saucut. File262144byte, depth4 requestpending.

[Client](../../experiments/exp1_spe/ssh_content_client.py) ghi/flush
attemptledger trướcSSHstdinwrite; mỗi request có một terminalrow, kể cả
EOF/partial/error/deadline. Reconcile ID/time/nonce/counter độc lập từ CSV,
không chỉ tin nhãn `ok`. Không dùng upload/dev/null làm chứng cứ nội dung đọc.

ĐườngSSH/stunnel, keys và service tree như baseline. Fwrapper dùng cùng
overlayH2, chỉ pre-mount honey cùngsize tại honey namespace:
[Fwrapper](../../lab/exp1_spe_ssh_content.py),
[B1wrapper](../../lab/exp1_spe_ssh_content_b1.py).
Đây là reopen-per-request; không chứngminh thay được FD/cache tồn tại trướccut
hoặc mọi trạng thái nghiệpvụ. Random-byte honey kiểm đường dữliệu, không độthật.

## Metric và hai phase đã khóa

[Protocol](../../experiments/exp1_spe/ssh_content_protocol.json),
[launcher](../../experiments/exp1_spe/ssh_content_campaign.py).

- `preflight`: 2freshtrial, F+Dredirect/control,60s,N1; kiểm runtime thật,
  collector/state/trigger/window. Không tự mở phasepilot, không import2lượt.
- `pilot`: phase riêng12freshtrial,N2,B1/F/F+D×redirect/control; chỉ sau
  reviewpreflight. Kiểm thêm noDpositivecontrols, budget hồi quy và
  Dwall≤medianFnoDwall+10ms.

[Analyzer](../../experiments/exp1_spe/ssh_content_analysis.py) đo bulk
**server→client**, không dùng mapuploadSSH của primaryanalyzer. Fixed20s,
RTTmedianTS-echo, wireTh, legacyexactseq và corrected-overlap riêng, KS500IPI
downstream chỉmôtả/empiricalpN/A tạiN1/N2. Không gọi wireTh là appgoodput.
Segmentmode làdiagnostic, không có gateSSHsegmentmode nhưH2.

Kiểm mọi publicTLSconnection/SYNidentity thay vì chỉ chọnlongestconnection.
Yêu cầu đúngmộtconnection ởmỗiarm, noRST, migrationok, alert_seq xác nhận
PSH/ACK100, đủ20s downstreambulk saucut trongredirect và matchedoffsetcontrol.
Không hạthreshold/đổithờilượng để ép đạt. Gatefunctionkhác budgethiệunăng;
mọi lỗi/performancefailure giữoutcome, khôngautoretry.

Appchecks: IDs/timestamps/nonces/counters khớp, size262144, clientexit0,
controlchỉreal; redirect córealtrướccut vàhoneychopostcutrequest,
postcutreal/other/failed0. Inflight giữriêng. Completiongap quanhcut là
khoảnggiữa lastpre/firstpostcompletion, gồm chu kỳ request thường; chưa gọi
là downtime thuần hoặc budgetP.

366testsPASS trướcpreflight: Pythonprocesspipes thật kiểmframing/counter,
reopenfile, EOF/partial/sai nonce/counter; syntheticPCAP kiểm đúnghướngdownload
và phát hiện reconnect; analyzer kiểmnonce/counter độc lậpnhãn thànhcông.
Chưa coi testpipes là chứngminh SSH/TLS/CRIU thực.
[Environmentpreflight](../operation/exp1-spe-full-20261113/ssh_preflight/receipt.json),
[job/trạngthái](../operation/handover.md).

Preflight2 đã audit: functional PASS, fixed20s performance FAIL.
[Báo cáo](../../results/trial/exp1_spe/ssh_content_preflight_kernel43_3600_20261113/AUDITED_REPORT.md),
[chẩn đoán và lý do chạy fresh pilot có noD](exp1-spe-ssh-performance-20261113.md).
Giữ primary và mọi failure; không import hoặc retry preflight.

Pilot12 đã audit: functional6/6; D honey đúng2/2 nhưng candidate0/2 vì
absolute RTT, chưa chọn vào full theo protocol. [Kết quả đầy đủ](../../results/trial/exp1_spe/ssh_content_pilot_kernel43_3600_20261113/AUDITED_REPORT.md).
