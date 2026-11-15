# Full/ablation Exp1 mã hóa — 2026-11-15

## Kết luận

Full giữ phiên/nội dung/isolation theo tiêu chí đã khóa, nhưng chưa đạt tàng hình cho mọi workload. Primary SSH20/20, H219/20, MQTT20/20 qua candidate budget; SSH content chỉ0/5 dù nội dung đúng5/5. Không đổi threshold, không retry/lọc performance failures.

O có đóng góp rõ ở H2: full19/20 so noO2/20. Paired full−noO giảm |ΔRTT|11,668ms (CI95 giảm4,908–18,429), giảm Δgap66,022ms (CI95 giảm35,213–96,831). D tạo honey cho H2/SSH, noD trả real như positivecontrol. A giữ legitimate trênvictim; noA divert legitimate5/5. Chưa chứng minh honey có độ tin cậy ngữ nghĩa hay chống giả IP.

## Nguồn và audit

640 lượt =320 matched redirect/control pairs. Primary N20/cell (480 lượt), suite N5/cell (160 lượt), bốn nhánh full/noO/noD/noA. Protocol `experiments/exp1_spe/full_protocol.json`; không import trial.

| Root dưới results/official/exp1_spe | Block được chọn | Lượt |
|---|---|---:|
| full_ablation_kernel43_3600_20261114 |1–3|168|
| full_ablation_resume4_kernel43_3600_20261114 |4–9|208|
| full_ablation_resume10_kernel43_3600_20261114 |10–20|264|

Root1 block4 dở doENOSPC; root2 block10 dở do user shutdown: loại nguyên block, giữ nguyênraw. Không cộng số checkpoint completed_runs gồm partial vào N. Ba boot; nhánh ghép cặp cùngblock. Suite chỉ thuộcboot1–2.

[Raw/numeric audit](analysis/raw_numeric_audit.json) PASS:18600 file selected đượcSHA256,9624 SHA gốcroot3 khớp;155 source/root frozen vàcurrent khớp (465+465checks). Đủ640 coreartifact/invocation;1280 hostpolicyreadback và640 cpulock/IRQwithinboot khớp. Image/protocol/kernel/Python đồng nhất. Stack đãdừng.

**Giới hạn integrity:** root1/2 ngắt trước khi sinh artifact_hashes.json; SHA mới chỉinventory hiện tại, không chứng minh raw chưa từng đổi trướcaudit. IRQaffinitydistribution khớp ba boot nhưng chưa xác nhận deviceidentity; không coi distribution là mapping thiết bị. Endpointreadback không loại trừ transient giữa hai lầnđọc.

## Hiệu năng và ứng dụng

Mean ± sampleSD [t-CI95%], mỗi matched pair là một mẫu. Candidate dùng ngân sách protocol đãkhóa; gap báo riêng, không tự thêm ngưỡng. Functional là hành vi kỳ vọng từngnhánh: noD/noA positivecontrols có thểfunctionalPASS dù không cung cấp honey/isolation.

| Workload/nhánh | N | Expected functional | Candidate | ΔRTT ms | ΔTh % | Δgap ms |
|---|---:|---:|---:|---|---|---|
|a_suite/full|5|5/5|N/A; control 4/5|N/A|N/A|N/A|
|a_suite/noA|5|5/5|N/A; control 3/5|N/A|N/A|N/A|
|a_suite/noD|5|5/5|N/A; control 3/5|N/A|N/A|N/A|
|a_suite/noO|5|5/5|N/A; control 4/5|N/A|N/A|N/A|
|content_h2/full|5|5/5|5/5|0.138 ± 0.206 [-0.117; 0.394]|0.000 ± 0.001 [-0.000; 0.001]|-0.052 ± 0.371 [-0.513; 0.408]|
|content_h2/noA|5|5/5|5/5|-0.139 ± 0.313 [-0.527; 0.249]|0.000 ± 0.000 [0.000; 0.000]|0.047 ± 0.096 [-0.072; 0.166]|
|content_h2/noD|5|5/5|4/5|0.102 ± 0.201 [-0.148; 0.351]|-0.941 ± 2.105 [-3.554; 1.672]|38.408 ± 85.644 [-67.933; 144.749]|
|content_h2/noO|5|5/5|4/5|0.420 ± 0.417 [-0.098; 0.937]|0.785 ± 1.756 [-1.395; 2.966]|0.175 ± 0.340 [-0.247; 0.597]|
|content_ssh/full|5|5/5|0/5|13.407 ± 17.593 [-8.437; 35.251]|-0.579 ± 1.152 [-2.009; 0.852]|21.708 ± 48.586 [-38.619; 82.035]|
|content_ssh/noA|5|5/5|2/5|47.333 ± 44.668 [-8.129; 102.795]|-0.079 ± 0.055 [-0.148; -0.011]|-0.004 ± 0.018 [-0.026; 0.018]|
|content_ssh/noD|5|5/5|2/5|8.327 ± 7.768 [-1.319; 17.973]|-0.530 ± 1.154 [-1.963; 0.903]|18.753 ± 41.911 [-33.286; 70.793]|
|content_ssh/noO|5|5/5|0/5|-27.187 ± 92.268 [-141.752; 87.379]|-0.028 ± 0.050 [-0.090; 0.034]|-0.056 ± 0.083 [-0.159; 0.048]|
|mqtt_witness/full|5|5/5|5/5|0.007 ± 0.126 [-0.149; 0.163]|-0.009 ± 0.028 [-0.044; 0.025]|6.115 ± 0.137 [5.945; 6.285]|
|mqtt_witness/noA|5|5/5|5/5|-0.008 ± 0.027 [-0.042; 0.026]|0.011 ± 0.027 [-0.023; 0.044]|6.403 ± 0.193 [6.164; 6.643]|
|mqtt_witness/noD|5|5/5|5/5|0.044 ± 0.056 [-0.025; 0.114]|-0.003 ± 0.028 [-0.038; 0.032]|6.077 ± 0.319 [5.681; 6.473]|
|mqtt_witness/noO|5|5/5|5/5|-0.060 ± 0.077 [-0.156; 0.036]|0.012 ± 0.014 [-0.006; 0.030]|1.923 ± 3.448 [-2.358; 6.205]|
|primary_h2/full|20|20/20|19/20|-0.058 ± 0.718 [-0.394; 0.278]|-0.158 ± 0.705 [-0.487; 0.172]|4.374 ± 18.800 [-4.424; 13.173]|
|primary_h2/noA|20|20/20|17/20|0.070 ± 0.387 [-0.111; 0.250]|-0.472 ± 1.154 [-1.012; 0.068]|12.872 ± 30.811 [-1.548; 27.292]|
|primary_h2/noD|20|20/20|17/20|-0.116 ± 0.503 [-0.352; 0.119]|-0.467 ± 1.141 [-1.001; 0.067]|13.733 ± 33.211 [-1.810; 29.277]|
|primary_h2/noO|20|20/20|2/20|2.564 ± 18.998 [-6.327; 11.455]|-1.490 ± 6.226 [-4.405; 1.424]|70.396 ± 64.023 [40.433; 100.360]|
|primary_mqtt/full|20|20/20|20/20|0.144 ± 1.153 [-0.396; 0.683]|-0.007 ± 0.027 [-0.020; 0.005]|0.024 ± 0.145 [-0.044; 0.092]|
|primary_mqtt/noA|20|20/20|20/20|-0.432 ± 1.659 [-1.209; 0.345]|0.007 ± 0.020 [-0.002; 0.017]|0.018 ± 0.167 [-0.060; 0.096]|
|primary_mqtt/noD|20|20/20|19/20|-0.171 ± 1.734 [-0.983; 0.640]|-0.002 ± 0.031 [-0.016; 0.013]|-0.050 ± 0.154 [-0.122; 0.022]|
|primary_mqtt/noO|20|20/20|20/20|-0.018 ± 0.171 [-0.098; 0.063]|-0.004 ± 0.027 [-0.016; 0.009]|0.196 ± 0.847 [-0.200; 0.592]|
|primary_ssh/full|20|20/20|20/20|-0.007 ± 0.063 [-0.037; 0.022]|0.007 ± 0.084 [-0.032; 0.046]|-0.020 ± 0.450 [-0.231; 0.191]|
|primary_ssh/noA|20|20/20|20/20|-0.002 ± 0.041 [-0.021; 0.018]|-0.009 ± 0.022 [-0.019; 0.002]|-5.968 ± 14.777 [-12.884; 0.948]|
|primary_ssh/noD|20|20/20|20/20|0.026 ± 0.053 [0.002; 0.051]|0.014 ± 0.032 [-0.001; 0.029]|-6.033 ± 19.781 [-15.291; 3.225]|
|primary_ssh/noO|20|20/20|20/20|-0.036 ± 0.234 [-0.145; 0.074]|-0.011 ± 0.107 [-0.061; 0.039]|-5.193 ± 22.403 [-15.678; 5.292]|

Fullprimary candidate Wilson95: SSH/MQTT20/20=[0,839;1], H219/20=[0,764;0,991]. FullsuiteN5:5/5=[0,566;1],0/5=[0;0,434]. CI không chứng minh tương đương; N5suite nhỏ.

H2/fullblock10 fail |ΔTh|≤2%; SSHcontent/full5/5 fail |ΔRTT|≤3ms, block3 còn failthroughput. Relay fallback mốc tap end giữ quy tắc đãkhóa trước campaign; không khẳng định thời điểm đóngclient thực khi tap thiếuFIN.

Aredirect kỳ vọng20/20; full/noO/noD giữlegitdiverted=0; noA có208/202/208/213/218 responselegit bịdivert theo block1–5. Control expected: full4/5,noO4/5,noD3/5,noA3/5. Sáufailure đều `actual_alert_packet100` (ordinal Snort lệch), giữtrongkếtquả. Performance A chỉmôtả; không gọi A budgetpass.

## KS mô tả

Đúng500IPI/cặp sauhandover, null từ cáccontrolkhác cùngnhánh/giao thức;>=6controls. [KS12cells](analysis/ks_combined.json). Sharedcontrols và nhiều boot giới hạn exchangeability; không dùng KS làm gate.

| Cell | Median D | Detection@0,10 | Wilson95 |
|---|---:|---:|---|
|primary_ssh/full|0.138|0/20|[0.000;0.161]|
|primary_ssh/noO|0.096|3/20|[0.052;0.360]|
|primary_ssh/noD|0.110|4/20|[0.081;0.416]|
|primary_ssh/noA|0.116|1/20|[0.009;0.236]|
|primary_h2/full|0.027|0/20|[0.000;0.161]|
|primary_h2/noO|0.040|4/20|[0.081;0.416]|
|primary_h2/noD|0.033|1/20|[0.009;0.236]|
|primary_h2/noA|0.048|1/20|[0.009;0.236]|
|primary_mqtt/full|0.048|0/20|[0.000;0.161]|
|primary_mqtt/noO|0.056|0/20|[0.000;0.161]|
|primary_mqtt/noD|0.050|1/20|[0.009;0.236]|
|primary_mqtt/noA|0.061|1/20|[0.009;0.236]|

Full0/20 cảbagiaothức (upperCI16,1%) không chứng minh bất khảpháthiện. SciPy có exact→asymp fallback; pSciPy chỉreference, scoreD và empiricalp quyếtđịnh detection mô tả. Không ghi sốfallback vìlogkhôngđếm.

## So B1 — mô tả khác campaign

| Primary | B1 N20: ΔRTT ms / ΔTh % / budget5 | Full N20: ΔRTT ms / ΔTh % / budget5 |
|---|---|---|
|ssh|+0,720 / +0,015 /20/20|-0.007 /+0.007 /20/20|
|h2|−36,600 /−47,330 /0/20|-0.058 /-0.158 /19/20|
|mqtt|−0,099 /+0,001 /20/20|+0.144 /-0.007 /20/20|

B1 khác thờiđiểm/boot/campaign vàfrontend; không suycausal paired full−B1, không nhập B1 vàoN. [B1audit120](../baseline_b1_replace18_kernel43_3600_20261113/AUDITED_REPORT.md). MQTT TCP1883 khôngTLS.

## Chi tiết kiểm tra

[Paired effects](analysis/REPORT.md) và [machine-readable means/SD/CI/Wilson](analysis/analysis.json). [SHA inventory](analysis/selected_raw_sha256.json). [Byboot](analysis/by_boot.json): H2/full candidate3/3,6/6,10/11; suite chỉboot1–2 nên không đại diệnboot3. [Paired CI audit](analysis/paired_numeric_audit.json):72/72 kiểm mean/sampleSD/t-CI khớp độc lập. [A control-null](analysis/a_control_null.json):5control/nhánh,10cặp phụthuộc/nhánh, giữcảcontrolfunctionalfailures. Fullcontrol-vs-control |ΔRTT|>3ms ở8/10 attacker_old,7/10 legit_old,9/10 attacker_new,9/10 legit_new; nền biếnthiên lớn nên không quy mọi chênh lệch A cho migration. Khôngghép40nullpair thànhN40độclập, không dùngnullđổi threshold. Không sửa sourceđo.

## Bổ sung rà runtime — 2026-11-15

Policy/readbackPASS khôngđồngnghĩahardwarehoạtđộnggiốnghệt. Cópackage-throttlecounter tăngở40/640run vàhostswapout tăngở34/640run trongmonitor (gồmsetup/traffic); khôngsuyđây làsốrunbịảnhhưởngmetric. CPU2corecounterkhôngtăng; thiếufrequency/corecounter choCPU4–7. Packageevent cóthểthuộccorelạivàhostswapkhôngphảilabswap. Maxnhiệtmẫu97°C vẫndưới guard98°C.

Một admission ghi package-throttle time+18,047s (block17SSH/noOredirect; runmonitor+14,091s), mộtcontrol ghi hostswapout+1,68GiB (block2H2content/full). Cảhaipairvẫnđạtcandidate. H2fullblock10fail khôngghithrottle/swap; SSHcontentfullblock1–4fail cũngkhôngghi. Chưachứngminh causal, chưa loạitrừnhiễuảnhhưởngchỉsố. Giữmọirun, khônglọc/retry. [Chi tiết/nguồn và giới hạn](../../../../docs/findings.md).
