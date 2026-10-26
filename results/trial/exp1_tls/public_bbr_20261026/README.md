# BBR trên endpoint cố định — 2026-10-26

Đã chạy đủ6lượt, không chọn official; kết quả ở cuối.

Giả thuyết: thay CC ở namespace victim/honey đang được CRIU restore là yếu tố
cần tách khỏi pacing phía public. Lần BBR-all trước restore bind lỗi; chưa biết
BBR có gây lỗi đó không. Giữ victim/honey CC mặc định; bật BBR chỉ namespace
front/a1 trước tạo socket. **front có cả public và private socket, nên private
socket phía front cũng dùng BBR**; socket backend cần restore không đổi CC.
Không khẳng định thử này chứng minh nguyên nhân lỗi bind trước.

Kỹ thuật ngoài bài: relay TCP cố định không giải mã, private CRIU, switch riêng,
fq pacing52Mbps, H2 16stream/object256KiB, BBR kernel hiện có. Không gọi BBRv3;
kiểm runtime congestion_control.json mỗi namespace. Giữ cùng hai control quanh
mỗi redirect45s; CUBIC và BBR có cohort riêng. N=1 redirect/phương án chỉ scouting.

Primary giữ analyzer: cửa sổ20s theo handover_done, mọi chunk500IPI p>0.10,
|deltaTh|<=2%, deltaRTT<=3ms, retrans<0.2%, phiên tiếp tục, backend chuyển thật.
Đo control2/control1 ở cùng offset để tách nền nhiễu; không đổi min thành median,
không chọn cửa sổ đẹp hoặc chỉnh timestamp. Nếu migrate fail: giữ raw, không
báo postredirect hay chọn official. Muốn promote cần đủ chức năng và lặp độc lập.

Lệnh: PYTHONPATH=. systemd-inhibit --what=sleep --mode=block --why='RCD TLS' /home/odixe/Tools/miniconda3/envs/rcd/bin/python scripts/isolated_trial.py --out results/trial/exp1_tls/public_bbr_20261026/session -- /home/odixe/Tools/miniconda3/envs/rcd/bin/python scripts/run_public_bbr_trial_20261026.py


## Kết quả hoàn tất — 23:05 UTC+7

Đủ6exit0, clockOK/0step; cảhai backend migrate.ok=true,0RST/retrans,
phiên tiếp tục. BBR đúngfront/a1, backendh1/h2vẫnCUBIC. N=1redirect/phươngán,
thứtựCUBICtrướcBBRsau, chưa tách time/orderconfound; không suy hiệuquả tổngquát.

| Diagnostic | CUBIC | BBRnamespace cốđịnh |
|---|---:|---:|
| Thcontrol→redirect,Mbps |49.734166→49.734166|47.500192→47.490346|
| deltaTh,% |0.000|−0.020729|
| deltaRTT,ms |0.011921|0.004053|
| Migratewall,s |0.219|0.121|
| Primary KS pmin |1.336e−128|4.458e−43|
| Primary fail/total windows |156/171|125/163|
| Control-repeat KS pmin |8.078e−112|5.918e−34|
| Control-repeat fail/total |152/171|125/164|
| Primary Dmedian |0.254|0.140|
| Control-repeat Dmedian |0.274|0.168|

Cảhai đạt deltaTh/RTT/retrans/session nhưng **KSfail**. Control-repeatDmedian
còn lớn hơn primary ở cảhai; không thể kết luận migration là nguồn duy nhất,
cũng không chứngminh migration không tác động. Windowcount khác vì sampleIPI
khác; không chỉ so sốwindowfail hoặc pmin trực tiếp rồi nói BBRđạt.

BBRđổi timing: IPI<=10us redirect84.29%→62.97%, median2→5us, p99~3947→1172us;
Th tuyệtđối giảm~4.51% so CUBIC và thấp~5.77% so mốcH2post50.4Mbps của paper.
Pacing có thayđổi burst nhưng chưa loại khácbiệt ECDF giữa control/redirect.
Không tối ưu theo mộtpmin, không đổi500IPI hay aggregation.

Lần trước BBRall lỗiCRIUbind; lần này publicnamespace chạy được nhưng chưa phải
repro paired chứngminh lỗi doBBRbackend. Muốn quy nguyênnhân phải testrestoreloop
cùng điều kiện và đổiCCbackendriêng; không suy từ mộtthànhcông.

Bài học: throughput gầnnhư nhau không đồngnghĩa timingphânphối giống nhau.
Giữtrial, chưa mởfullBBR vì vẫnKSfail/Thgiảm. Bước tiếp là controlnoise trên
nhiềulượt, đo burst/timingtheocapturepoint và xácnhận sampling tácgiả;
không tiếp tục đổiqdisc vôhạn chỉ để chọnpđẹp. `comparison.json` có D/quantiles/
lag1 và cảcontrolrepeat, metricprimarykhôngđổi. RawPCAP được hash trong
`evidence_manifest.json`, giữlocalignored.

Lỗi côngcụ tổnghợp: `sum(numpy.bool_)` thànhnumpy.int64 khiếnjsonserializefail;
log giữ `analysis_serialization_failure.log`. Castint ởcount rồi rerunanalysis
trênrawnguyênbản, không chạy lại mạng. 80tests pass; actualscript rerunexit0.
