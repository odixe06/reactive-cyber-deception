# Exp1 official baseline — timeout và khôi phục

**Cập nhật2026-11-06:** raw hai campaign baseline dưới đây đã xóa theo user để
chạy mới dưới CPU lock. [Receipt/provenance](../operation/baseline-reset-20261106/README.md).
Mô tả bên dưới là lịch sử; link raw cũ không còn khả dụng. Trial diagnosis giữ nguyên.

Job `rcd-exp1-baseline-official-20261105` failed23:34:50UTC+7. Root gốc
`results/official/exp1/paper_baseline_20261105` giữ nguyên snapshot/raw.
Không phải full cải tiến; TCPcore tác giả, tải/rule/tài nguyên đã khóa.

## Artefact đã kiểm

- Run1 `controls/baseline/one_sat_r1`: hoàn tất250reply, metadata/integrity/
  allocation/study có đủ. Thời gian samples~955s, CPUcontroller TB97.58%.
- Run2 `baseline/one_sat_r1`: host runner timeout1200s;210reply đúng/250,
  request211 timeout,0alert/0redirect. RTT cuối trước timeout~5.8s,
  CPUcontroller TB98.21%; hostCPU TB~11.13% không đồng nghĩa controller rảnh.
- Controller không OOM. Exit137 xuất hiện khi compose stop sau timeout;
  không dùng nó làm bằng chứng controller tự crash/OOM trong workload.
- Python lab còn sống sau khi host docker-exec timeout và `mn -c` đã xóa
  namespace. Đã kiểm đúng argv/outputroot của PID39001 rồi SIGTERM tiến trình
  đó. Network-unreachable ở sender sau cleanup không tự chứng minh tải ban
  đầu không được gửi.
- Raw RTT/PCAP/backend còn; thiếu meta và toàn bộ30 báo cáo generator lúc dừng.
  Capture không có drain chuẩn. DAQknown/drop0 và đủID đã quan sát tại IDS,
  nhưng chưa biết actualICMPrate/độ đầy đủ toàn bộ capture như lượt hoàn tất.
- Lưu thêm controller/IDS stdout, runtime thu gọn không có env, allocation,
  study, `outcome.json`, `meta.json` đánh dấu **completed=false,
  metadata_origin=timeout_recovery, finished=null**. Metadata khôi phục từ
  invocation đã biết, không nhận là lab tự hoàn tất. Integrity được recompute.
  Không đổi raw RTT/PCAP/backend gốc.

Nguồn: [failure receipt](../../results/official/exp1/paper_baseline_20261105/baseline/one_sat_r1/failure_recovery.json),
[partial metrics](../../results/official/exp1/paper_baseline_20261105/partial_review/run_metrics.csv).
Receipt lúc đầu ghi phương án giữfailedobservation; user sau đó yêu cầu chạy
lại lượt lỗi, quyết định mới dưới đây thay phương án đó. Các sốpartial vẫn báo.

## Nguyên nhân xác nhận và phần chưa tách

Đã xác nhận bug harness: timeout chỉ ở host, không bảo đảm dừng Python trong
container; meta chỉ ghi cuối nên mất denominator/không thể finalize lượt;
scheduler dừng vì không cómeta. Test ở callsite `run_one` tái hiện đỏ trước sửa.

Đã quan sát baseline/controller gần trầnCPU, RTT tăng và detector khôngalert;
chưa cô lập tỷ trọng logging, PacketIn queue hay quá trình cleanup trong tổng
chậm. Không sửa mã tác giả/logging/rule/load để cải thiện kết quả. Lượt mới có
thể tiếp tục cho kết quả thất bại do quá tải, phải giữ trong bảng.

## Sửa và protocol chạy lại

Chỉ sửa driver `rcd/netexp/run_exp1.py`, không sửa lab/controller/baseline/
analyzer/rule/workload/resource config:

1. Bọc lab bằng GNUtimeout **trongcontainer**, cùng1200s; INT rồi KILL nếu quá
   10s cleanup. Outerhost1230s dành cho kết thúc/thu thập, không kéo workload
   quá1200s. Ghi dấu timeout rõ cả trường hợp forcedkill137; không tự coi mọi
   SIGKILL là timeout.
2. Ghi invocation/outcome riêng. Nếu timeout sau khi có RTTfile mà thiếumeta,
   ghi metadata khôi phục có completed=false. Timeout trướcworkload hoặc lỗi
   setup không giảmeta; vẫn dừng để audit.
3. Stop/join hostmonitor trước đóng file. Analyzer chung không đổi. Báo cáo
   thêm completed/timed_out/returncode; thiếugeneratorreports thì actualrate
   unknown, không biến thành0PPS. RTT không đo được không được trừcontrol như0.
4. Unit regression giữđủdenominator/partialstdout, normalmeta không đổi,
   setupfail vẫnfail, phân biệt deadlineSIGKILL/OOM chưa rõ. Kiểm thật Docker
   timeout0.2s trả124, Pythonfinally chạy, elapsed0.231s.

User yêu cầu chạy lại lượt lỗi để đồng nhấtN. Vì chưa cóblock14run nào hoàn
chỉnh, chạy mới **cả cặp control–baseline đầu** rồi phần còn lại; không nhập
control cũ vào cặp mới cách xa thời gian. Root mới:
`results/official/exp1/paper_baseline_recovery_20261105`. Fresh280run:
120primary+120control+40probe,20/cell. Haiattempt gốc giữ riêng sự cố, không
được xóa khỏi lịch sử hoặc biến thành trial để che lỗi; báo282attempt vật lý
nếu campaign mới hoàn tất,280observation ở thiết kế cân bằng và2 trước sửa.
Timeout mới ghi đầy đủ là outcome, không retry đến khi đạt.

Không dùng `--continue-from` để bỏ partialblock rồi âm thầm thay kết quả.
Không cần thêm cơ chế import/link quan sát cũ; scheduler giữ nguyên snapshot.
Manifest rootmới đóng băng driver đã sửa; profile/images cùngboot,45/46file
khác driver giữSHA nhưrootgốc trong preflight trướcchốtfull. Sauđó userchốt
THL+Clock/gomtransport; canonicalfullconfigs vàschedulerstage3diagnosis thay
đổi cóchủđích, nhưng17criticalbaseline/config/analyzervẫngiữSHAoriginal.
Useryêucầukiểmtimeoutdoconfighaymethod trướcchạydàilại; rootrestartchờ
trial3runbaseline_diagnosis. Khôngđổiload/rule/hardware đểcứuoutcome.
Bộ test cuối và job/PID/trạng thái ở
[handover](../operation/handover.md).
