# H2: capture native nanosecond và audit lượng tử hóa — khóa trước chạy

## Giả thuyết mới và bằng chứng dẫn tới thử

Headroom đủ36run: sourceIPI p10/p50/p90~231–232/233/234–235us; arrival
p10~222–229/p50~233/p90~236–240us khi khôngqueue dư. Same52/52 đưa arrival
về232/233/234 nhưng thêm11–18mspathdelay; mọiarm vẫn0/3KS, cảrepeat cũngfail.
Sai khác chỉ vàius trên phân phối hẹp có thể đổi lượng mass ở các tick1us.
Audit cũ đã bác lỗi công thức/epochfloat là nguyênnhân chính, nhưng không
khôi phục được timestamp dưới1us đã mất trong capturemicrosecond.

Dự đoán: nếu lượng tử1us gây phần đáng kể khácbiệt KS, native-ns và bảnfloor vềus
trên chínhcùngpacket phải đổiD/p/verdict nhiều. Nếu hầu hết verdict giữ thì
bác vai trò lượng tử hóa như giải pháp chính. Không chọn resolution theo p đẹp;
report cả hai và repeatcontrol/source/arrival, giữ official/primary cũ.

## Thiết kế và cơ chế ngoài bài

3rep, mỗi rep1redirect+2controls mới, đảo phase order rep2. Giữ FQsource52Mbit,
GSO1, không returnTBF,16H2streams/object256KiB/45s, oneTCP,150ms, IDS mirror,
relay/privateCRIU như headroom_control. Cùng images/source/resources.
Chỉ thay tcpdump qua PATHwrapper thêm `--time-stamp-precision=nano`; không
thaytraffic, mã phân tích chính, rates, cửa sổ500IPI hay ngưỡngp>.10.
Phải kiểm pcapture magicnano và cósub-us timestamp thật, không chỉ đổi nhãn precision.
Không gọi ns là đảm bảo accuracy nanosecond hoặc hardware timestamp.

Native-ns dùng integer ticks. Diagnostic floor(ts_ns/1000) rồi diffintegerus,
chọn cửa sổ/timebounds từ native-ns **một lần**, giữ đúng cùngpacket vàblock500.
So ns/us trong mỗi matchedpair vàrepeatpair, D/p từngwindow/flipcount. Không
round IPI trực tiếp, không jitter padding, không đổi sample size/hai mẫu/loạioutlier.
Không cần ghi thêm giantPCAP đãlượngtử; giữ nguyên native raw vàhash manifest.

Paper không công bố captureprecision, hardwaretimestamp hay cách gộppvalues.
Đây là kiểm phươngpháp đo ngoài bài, không chứng minh tác giả đã dùng ns hoặc sai.
Relay/CRIU/FQ/GSO1 vẫn là các kỹthuật ngoài bài đã mô tả ở cohorttrước.
Đã chạy sau cohortMQTT/Exp2 hoàn tất, trước Exp4; không trộn source/image
trong cohort đangfreeze. Source khóa sau preflight/resolution đã kiểm.

Nguồn chính [libpcap timestamp](https://github.com/the-tcpdump-group/libpcap/blob/master/pcap-tstamp.manmisc.in)
và [tcpdump](https://github.com/the-tcpdump-group/tcpdump/blob/master/tcpdump.1.in).

## Kết quả đã kiểm:9run /3networkrep

Preflight nano magic/sub-usfraction1.0. Full9run exit0; clockOK/0steps,
hostCPU8.40%, source/imagehash giữ nguyên. [Conditions](session/conditions.json),
[comparison](comparison.json), [mọi D/p](window_tests.csv), [raw hashes](raw_manifest.json).
2052 window-pairs diagnostic (không là2052networkrep): cùng records/500IPI/boundaries,
0window cóIPIâm. 354verdictflips=17.25%:351nativefail/uspass,3nativepass/usfail.

| Rep | Điểm / cặp | Native fail/171 | Floor-us fail/171 | Verdict flips |
|---:|---|---:|---:|---:|
| 1 | arrival/redirect_control | 40 | 30 | 10 |
| 1 | arrival/repeat_control | 61 | 40 | 21 |
| 1 | source/redirect_control | 52 | 25 | 27 |
| 1 | source/repeat_control | 75 | 33 | 44 |
| 2 | arrival/redirect_control | 67 | 48 | 19 |
| 2 | arrival/repeat_control | 73 | 58 | 15 |
| 2 | source/redirect_control | 78 | 37 | 41 |
| 2 | source/repeat_control | 75 | 45 | 30 |
| 3 | arrival/redirect_control | 83 | 64 | 21 |
| 3 | arrival/repeat_control | 81 | 56 | 25 |
| 3 | source/redirect_control | 106 | 63 | 45 |
| 3 | source/repeat_control | 100 | 44 | 56 |

Primarynative cả3run giữsession/noRST/0retrans,|ΔTh|<=.00233%, ΔRTT<=.00167ms,
nhưng KS **0/3**; minp1.98e-6/1.87e-19/1.95e-16. Floor-us cũng0/3primaryKS,
repeatcontrols đều trượt cảhai resolution. Không chọn official hoặc đổi primary.

## Bài học / nguyên nhân đã loại và chưa rõ

Độ phân giải có ảnh hưởng KS đáng kể trên phân phối IPI hẹp; microquantization
thường che khác biệt nhỏ, không phải lời giải cho KS đang trượt. Bằng chứng không
hỗ trợ giả thuyết “chuyển nano sẽ đạtgate”. Không kết luận công thức của tác giả
sai hoặc tác giả dùng resolution nào khi PDF không nêu. D/p giữa các run còn
chịu thay đổi source/path/null; không quy toàn bộ cho migration khi controls
cũngtrượt. Chưa đo timestampaccuracy/hardwareclockerror; precision≠accuracy.
Không lựa resolution bằng p cao và không gộp nhiềuwindow phụ thuộc thànhNrep.

Native/floor-us trên cùngrecords là audit độ nhạy phép đo, không trafficimprovement.
Cải tiến tiếp phải kiểm source/socket/path hoặc thiết kế lấy mẫu tác giả, không
làm mịn/round dữ liệu để đạtp. Source/arrival/control-repeat đều giữ để phân biệt
nguồn biến thiên; quan sát đủRTT/Th tốt không bắt buộc cảECDF giống.
