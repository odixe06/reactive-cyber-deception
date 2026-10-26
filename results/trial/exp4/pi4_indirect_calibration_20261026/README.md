# Pi4 CPU surrogate: bác bỏ cặp tham chiếu — 2026-10-27 00:02 UTC+7

**Đã dừng, không resume/promote.** User yêu cầu kếtthúc phiên.
Đủ10benchmarkCPU (1base+9capped) và4lượt mạng; không đủ lô12dựkiến.
Tấtcảrawgiữ, officialkhôngđổi. Hai profile chỉ mô tả budgetIntel0.46/0.50,
không được diễn giải thành Pi1.5/1.8GHz hay so phiênbảnPi nào gầnpaperhơn.

## Vì sao bác bỏ

Nguồn [1500](https://github.com/ThomasKaiser/sbc-bench/blob/master/results/3EgS.txt)
và [1800](https://github.com/ThomasKaiser/sbc-bench/blob/master/results/3Gia.txt)
cùng Pi4Rev1.1/1GB/armhf/Buster/kernel5.10/p7zip16.02, nhưng actualworker
trong firstbenchmark **4 vs1**. 1500CPUusage100% chỉ vì tasksetmộtcore, không
chứngminh mộthread. Source version sbc-bench0.8.4/0.8.5 cũngkhác. Log có
maxdict24vs25, đãchọnrow24chung nhưng trước chạy đọc thiếu workerheader.
Vì vậy aggregatebenchmarkkhớp cũng không tạo so sánh hai xung cùngrecipe.
Raw/reference hash/source ởreference/index.json; reference_validation.json
valid=false. Mismatchthread làlỗithiếukiểmthamchiếu, khôngphải sự cố vận hành.

## Cách đã thử, giữ để tránh lặp

Host7zr26khôngdùng; DockerUbuntu22/p7zip-full16.02+dfsg-8, Ecore8,
4GiB/no-swap, `7zr b 1 -md24 -mmt1`. Targetnhầm từrow24Ratingwallmean:
1666/1892MIPS, khôngR/U; thamchiếuPi1GB/32bit khácpaper4GB.
Base1coremean3822MIPS. Rulepredeclared: quota target/base làmtròn100us,
period10ms,3replicate; medianmean±5%, tốiđa1lầnsửa. Kếtquả:
1500q4400→4600/median1662;1800q5000/median1800.5 (meanall3~1793.17,
lệch−5.22%). Compression/decompression còn lệch lớn, khôngkhớpRyu.
`calibration.json` là artefact lịch sử trước bác bỏ, không phải configđượcchọn.

## Mạng đã chạy trước phát hiện

Cùng flow/rule/120replytarget/10ICMPclosedpreload25, khôngICMPcache/hping/LLM.
ControllerpinEcore8, budget0.46/0.50,4GiB/no-swap; lab/IDS12–15ngoàiRAMbudget.
Thứtự q46normal/q50normal/q46sat/q50sat. N=1/case, chưa đủ3/case.

| Budgethostcore | RTTnormal,ms | RTTsat,ms | RSSRyunormal/sat,MiB |
|---|---:|---:|---:|
|0.46|155.536|345.413|49.6/49.8|
|0.50|155.758|328.265|49.5/49.7|

Cả4đủ120reply/alert100/cut101,0loss/0RST/0retrans, IP/MAC/TTL/headergiữ.
Không RTTreply nào>500ms. Normal150ms cũngdo netemcấu hình; khôngdùng điểm
nàyhiệuchuẩnCPU. N1/khácscopeRAMCPU/invalidref =>khôngrankđộtrungthànhPi.
Đủ4meta, clockOK/0step. Saupháthiện dừngmởrộng, đểchildrunhiệntại xong rồi
interruptparent; network_sessionexit−2 làstopchủđích, khônglỗi mạng/suspend.
Lượtq50sat scope samplergap43s khi parentpaused: resourceprofileđánh dấu
irregular/incomplete; rawcontroller/RTTđủ. Không dùng memorysamplemaxlượtđó
để suy memorypeak platform. network_comparison.json giữ mọi lượt và flags.

## Guard / bài học / tiếp tục

`scripts/validate_pi4_references_20261026.py` đọc actualworkerheadertrướcrow24;
reject4vs1. Calibrationrunner vànetworkrunner revalidate trước chạy, cùng
referencehiệntại sẽexit1 **trước tạocontainerbenchmark/stack**. Hai regression
kiểm actualrawreject vàfixturematchingaccept;82tests pass2.52s.
Log guards/reference_validation.log giữ; helperfinal/source_final táchsnapshot
source/ trước mạng. Không sửa raw để qua guard.

Lần sau: source cùngversion/bitness/threadcount/dictionary/affinity và freqverified;
đánh giá riêng compress/decompress, thêm packetpathbenchmark nếu có. Không
lấy meanđẹp hoặcCPUusage100%thaymetadata. Nếu khôngcó rawmatched cho cảhai
thì phảighi thiếu, khôngfitquota bằngFig8. Khôngresumehairootfrozen; phươngán
hợp lệ mới dùngtrialrootmới vàplanmới. Không bắtusercóPi; mọi kếtluậntrênPC
vẫnphải côngkhai giới hạn hardware/OS/NIC/thermal.

Kiểm cuối: snapshot test banđầu giữ basename `test_*.py` trongresults gâypytest
import-file-mismatch. Đãđổi tênarchive thành `reference_validation_test_snapshot.py`
(giữbyte/hash), không đổi testthật; toànrepo82tests pass2.25s. Failurelog giữ
validation_collection_failure.log. Lần sau không để tênpytestcollect trongarchive.
