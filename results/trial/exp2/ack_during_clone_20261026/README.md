# Exp2 — tách ACK khi chờ cold clone

Giả thuyết từ PCAP fullpaired directboot: cả6run có4lần cùng serverpayload
32byte/seq/ACK ở delta~0.37/0.75/1.49/2.93s. Code blocking giữ cả clientACK
trong buffer, kể cả ACK đi kèm request kế tiếp; victim chưa nhận ACK có thể
retransmit mặc dù attacker đã nhận response. Đây là giả thuyết kỹ thuật, không
phải sự cố vận hành và chưa được coi đã xác nhận trước trial.

Hai giả thuyết khác: translator tạo duplicate sau cut; captureghi trùng. Dùng
thời điểm so với clone/cut, payload/seq và khoảngretry để phân biệt. Không chỉ
lấy noRST/noappLoss làm bằng chứng không có TCP retransmission.

## Kỹ thuật ngoài bài

Treatment vẫn blocking payload, KVM coldboot/CoW/2048MiB/1vCPU, image mask/repack
đãchọn, BIOS/diskboot, không directboot để tách biến. Khi cloneđangboot và chưa
bắt đầu handover: chuyển clientACK thật tới backend cũ và mirror IDS. Nếu ACK
đi kèm payload, tạo segment ACK-only từ header/options nhận được; giữ nguyên
frame request trong buffer, không gửi sớm payload tới victim. Không ACK hộ cho
byte chưa được client xác nhận. Update ACK/timestampstate nhưng chưa tăng
clientnextseq/requestcounter; payload chỉ xử lý khi replay sanghoney.

Chỉ áp flagsACK hoặcACK|PSH, không SYN/FIN/RST và không trong handoverhandshake.
Control config mặcđịnh cũ, flagfalse; imagecontroller giống nhau cảhai nhánh.
Đây là xử lý ACK bổ sung ngoài paper, không gọi là codefaithful của tác giả.

## Thiết kế kiểm trước chạy

- Handler regression qua TCPstate thật + recordingoutputseam; kiểm payload giữ,
  ACK không bịgiữ, default/cut/FIN giữbuffercũ. Seam này không thay kiểm checksum
  hay TCPstack thực trong full Mininet.
- Ba cặp CT/TC/CT,125request, cùngimage/cloneprobe/hardware; chỉ đổi flag.
- Đích: serverretrans giảm, vẫn125reply/alert100/cut101/noRST/IP/MAC/TTL/header
  giữ nguyên; readiness/RSS/RTT báo riêng. Không kỳ vọng ACKsplitting xóa blockingpause.
- Watcher pause tronglô, kiểm đồng hồ và khóa sleep quanhlô. Giữ mọi run/lỗi.

```bash
PY=/home/odixe/Tools/miniconda3/envs/rcd/bin/python
docker compose build controller
systemd-inhibit --what=sleep --mode=block --why='RCD ACK paired trial' \
  env PYTHONPATH=. "$PY" scripts/isolated_trial.py \
  --out results/trial/exp2/ack_during_clone_20261026/session -- \
  "$PY" scripts/run_clone_ack_trial_20261026.py
```

## Kết quả / chọn

Cả3control4retrans/run → cả3treatment0retrans/run, full125reply/alert100/cut101,
noRST vàIP/MAC/TTL/header giữ. Mỗi treatment5ACKforwardedevents, tất cảduplicate
control trước handover; `comparison.json` giữauditPCAP và`paired_deltas.csv`.
Clockmonitor đạt, cùngimage/bootpath; hỗ trợ nguyênnhân ACKstarvation, không phải
captureghi trùng hoặc directkernel. Handlerregression2fail/3pass→5pass; bổ sung
SYN/RSTguard và fullsuite80pass. Harness banđầu thiếuargack fixture, đãsửa trước
redrepro; logsetuperror giữ riêng, không dùng làm bằngchứng bug.

Readiness control3.902±0.576s → treatment3.906±0.581s; RTTmax3938.20→3933.00ms,
RSS333.73→326.23MiB. Chênhboot/RSS không được quy cho ACKsplit vớiN3;
**không** xóa blockingpause. Cải tiến chính được xácnhận ởTCP retransmission.

Chọn đủ3treatment thành cohortcải tiếnchính tại
[official](../../../official/exp2/ack_during_clone/README.md), không trộn với
3mask/repackcũ hay cohortWSL. Runner/campaign dùngmodeblocking_ack; modeblocking
vẫn giữbufferinggốc chođốichứng. Kỹ thuật ngoài bài khai báo ở trên/promotion.
