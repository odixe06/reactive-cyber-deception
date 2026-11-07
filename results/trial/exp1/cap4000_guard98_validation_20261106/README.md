# Validation cap4GHz/guard98 — 2026-11-06

**Đã audit đạt14/14,0exclusion.** Job hoàn tất15:10:51UTC+7;56sourceSHA,
actualCPU/RAM/images/startup/CPUlock/hostpolicy trước–sau đúng. PCAP/IDS thiếu0,
DAQknown/drop0;actualICMP≈2000PPS;alert/route đúng mọi run. Commonanalyzer
tính lại raw khớp integrity đã ghi. [Audit](audit.json),[metric](audited_run_metrics.csv),
[diagnostics vận hành](operational_by_run.csv).

Giữ methodoutcomes:echo-IDbaseline sai4replyID,correctcoverage98,4%,backend
missing2;p99≈329ms. Seq/satbaseline backendmissing2,p99≈324,6ms. Không sửa
coregốc hoặc loại các ca này để chọn runtime. Controls không có các fault này.
Clocks maxsample step≈0,0811ms. Activewindows thermal-state tổng0,010s trong
14run;loadedCPU2median4GHz,nosat0,4GHz theo governor. Không suy xungidle thấp
là thermal-loss hoặc bảo đảm mọi lượt sau không throttling. OutsideCPU p95max
5,91% ở batch này,khác các batch trước;không có causalheat-only comparison.

Đủ điều kiện vận hành để freeze profile chung và chạy fresh baseline20/cell;
validationN1/case không nhập officialN. Không cần thử guard/cap thêm theo dữ
liệu hiện tại;giữ boundedabort cho biến động host sau này.

Root mới sau [guard95](../cap4000_guard95_validation_20261106/README.md)
controlledpause0/14,3attempt chạm96°C dù configuredcap4GHz đúng.98 đã được
thử trong screening guard vàcap;không vượt98 hoặc tắt bảo vệ CPU để đủN.
Chỉ đổi ngưỡng95→98;CPU/RAM/profile/governor/EPP/minimum/turbo/AC/images/
workload/rule/commonmetrics giữ nguyên. Quạt firmwareauto. Snapshot nguồn mới.

Shared stagebaseline_runtime_validation:14run=6baselinecase+6matchedcontrols+
seq/nosat echo-ID/control. Guard98,resume80×10s,wait900s,max3attempt/block;
mọi exclusion giữ ngoài câyphântích. Bất kỳ exclusion nào cũng không được
gọi candidate validated dù14replacement hoàn tất. Method/detector/appfailures
là outcomes,không chọn runtime theo stealthpass.

Hostpolicy đọc tại campaignstart/pre/post;drift thì preserve+stop,không sửa
host tự động. Callbackaudit raw/56SHA/allocation/CLI/CPUlock/policy/DAQ/PCAP/
sender/clocks/methodoutcomes/exclusions. Wrapper successmarker chỉ workflow
ghi xong vàstackdừng,không phải thí nghiệm thành công. OfficialN vẫn0.
Nhiệt chỉ vận hành,không đưa vào kết quả chính thức hoặc module/ablation.
Nếu98 vẫn không qua,phải audit và xem lại cap/điều kiện trước thử tiếp,
không tự nâng trên98,giảmICMP hoặc đổi tải/resource ngoài phạm vi.
