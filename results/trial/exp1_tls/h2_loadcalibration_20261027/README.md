# H2: hiệu chuẩn lớp tính throughput — thiết kế trước chạy

Nhóm giữ pipeline trong phép so: chỉ đổi frontend fq maxrate, giữ GSO1,
1connection16streams, response256KiB, relay/privateCRIU/IDS, netem150ms,
CPU/RAM unlimited và cùng image/source trong cohort. Các cơ chế kế thừa relay/
CRIU là ngoài paper; nhãn nhóm không xác nhận baseline faithful hoàn toàn.

## Giả thuyết / kỹ thuật ngoài bài

Lô cũ maxrate52Mbit/s cho TCP payload~49.73Mbit/s. Frame1514B chứa payload1448B:
52×1448/1514≈49.733. Nếu cùng accounting đúng, source53.64Mbit/s dự báo payload
51.302Mbit/s, gần Table2 pre51.3. Đây là giả định hiệu chuẩn workload/L2-vs-TCP,
không phải cải tiến thuật toán hoặc cấu hình tác giả đã xác nhận. Không thay source
rate lần nữa sau xem KS; không thay return/ACK shaper52Mbit/s hoặc estimator.

## Cohort khóa trước

Hai arm: control52 và calibrated53.64; mỗi arm3rep×(redirect+2freshcontrols)=9run,
tổng18run45s. Đảo thứ tự arm/phase rep2. Capture native-us như các packet trials,
cùng flags và resolution cho hai arm. Không dùng lô timestamp-ns như baseline.
Không ghép partial/cross-reboot, không ghi đè runfolder đã có.

Primary giữ Attacker/bulk20s,500IPI/mẫu, mọi p>0.10; ΔRTT≤3ms, |ΔTh|≤2%,
retrans<0.2%, session tiếp tục/chuyển backend thật/noRST. Báo từng D/p window,
repeat-control, rate thực/segmentation/source-arrival timing/hostCPU và clock.
Th sát51.3 không chứng minh KS tốt hơn. Không chọn official nếu chỉ fit throughput.

## Trạng thái

Đã chạy đủ18 lượt; source/image/runtime rate/resource assertions đạt. ClockOK,
0jump, hostCPU8.39%. Precheckclientexit/migration không thay fullnoRST gate.
Kết quả giữ trial, không chọn official.

## Kiểm các nghi vấn KS — khóa trước cohort mới

Theo yêu cầu kiểm chứng tiếp: trên cùng 18 PCAP mới, giữ timestamp/packet selector,
so cross-run indexed500, nearest pre/post500 tại alert/completion, fixed pre-alert500
với mọi block post20s, adjacent-disjoint500 trong post20s. Thiếu501packet ghi N/A.
Control có event placebo theo cùng offset của redirect; không gọi placebo là chuyển thật.

D mọi test so ECDF độc lập; p exact và asymp báo cạnh nhau, không chọn method theo
p. ACF IPI lag1/5/25/100 và unique/zero fractions ghi từng flow/tap. Với cross-run
mỗi pair chọn window0/giữa/cuối theo index trước xem p; block permutation1/25/100,
seed20261027 cố định,999resamples hoặc toàn252assignment khi block100.
Giả định exchangeability/stationarity chưa được bảo đảm; sensitivity không chứng
minh error rate thật hay được phép đổi primary. Các window không là replicate mới.

### Theo dõi phương pháp số học thực dùng

Cohort18run đã xong, clockOK/0jump/hostCPU8.39%. Khi audit xuất hiện SciPywarning
`Exact calculation unsuccessful. Switching to method=asymp.`. Giữ log ban đầu,
chỉ ngắt phân tích để bổ sung per-window actual_method/warning và chạy lại trên
cùng raw; không chạy lại network hoặc đổi sample/seed/threshold. Snapshot trước
sửa ở `source/audit_fresh_h2_ks_preregistered.py`; revision ở analysis manifest.
Cột `p_exact_requested` nghĩa yêu cầu exact, không bảo đảm exact thực thi; cột
`actual_method` chỉ rõ fallback. Đây là kiểm tính minh bạch, không chọn method theo p.

## Kết quả và bài học

| Nhánh, N=3 | Th control TB±SD Mbit/s | Th redirect TB±SD | Primary KS đạt | Repeat-control KS đạt | Session/noRST strict ở redirect |
|---|---|---|---|---|---|
| FQ52 | 49.728954±0.007022 | 49.733201±0.000334 | 0/3 | 0/3 | 3/3 |
| FQ53.64 | 51.301482±~0 | 51.300130±0.002857 | 0/3 | 0/3 | 0/3;339/340/339RST cuối flow |

TCPpayload khớp dự báo overhead1514/1448, nhưng chưa xác nhận lớp đo của tác giả.
Không cố làm throughput giảm để bằng Table2post50.4; sai lệch trước/sau ở đây rất
nhỏ. Chỉ khớp absolute rate không là thành công thuật toán hoặc đủ chọn official.

- D của40.872test khớp ECDF độc lập đến1.11e-16. Exact/asymp0verdictflip;
  30fallback đã ghi actual_method. Cỡmẫu250/499/500/1000 đều0/3 primary mỗi arm.
- Nearestpre/post500 quanh alert/completion:6/6redirect đạt; fixedpre-alert so
  mọi post20s và adjacent-disjoint vẫn0/6. Khác sampledefinition/timehorizon/
  sốtest làm đổi kết luận; không xác nhận tác giả dùng nearest hoặc toànflow cùngnull.
- Cross-run500Attacker:301/1044windowfail; repeatcontrol342/1044fail. Không quy
  mọi fail cho migration. ACF lag1 âm−.482..−.168, không áp mô phỏngAR1dương cũ.
- Blockperm1/25/100 thayDkhôngđổi, fail34/40/33 trên72windowđãkhóa, standard22/72;
  không có cách đổi p nhất quán cứu được kết quả, không chọn block theo p.
- RST53.64 ở cả9/9redirect/controls ngoài20sprimary. Chưa gọi sessionpass dùclient
  exit0. Điều tra thêm [request cap](../h2_request_cap_20261027/README.md):
  Nginx1.18 cần directiveHTTP2riêng; giữ regression/bằngchứng ở trial khác.

[Từng18run](all_rounds.csv), [mọi D/p/method](ks_tests.csv), [348groups](ks_groups.csv),
[overview](overview.json), [terminal flags](terminal_flags.json),
[raw SHA](raw_manifest.json), [snapshot integrity](cohort_integrity.json).
[Báo cáo các nghi vấn và giới hạn](../../../../docs/analysis/ks-fresh-confirmation-20261027.md).
