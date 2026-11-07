# Exp1 — screening8/cell và đề xuất module

User đã chốt sau screening: **Full=T+H+L+Clock**, cùng metricbaseline; gom
T+Clock thành **T***, baablation chính bỏT*/H/L. Kết luận đo dưới đây giữ
nguyên: L có lợi tài nguyên, chưa chứng minh thêm lợi ích timing attacker ở
profile Exp1 đã khóa. [Định nghĩa metric chung](exp1-metrics-20261105.md) áp
dụng baseline trước khi so full/ablation.

Đủ208run/8block, mỗi boot4block. Audit90/90source snapshots,208/208allocation/
image vàrecompute integrity khớp;43measurement/profile sources giống giữa boot.
Không exception controller; DAQknown/drop0, capture/IDS đủ protectedrequest;
actualICMP≥99.9976%nominal, maxclockstep0.084ms. Giữ partialblock5 cũ và pilot
riêng, không đưa vàoN8. Mean±SD/pairedCI báo riêng mỗi bootN4, không xem packet/
attacker làreplicate.8lượt không chứng minh không có lỗi hiếm.

| Nhóm | Hiệu ứng quan sát | Đề xuất |
|---|---|---|
| T: transport metadata | BỏT đổi fingerprint/options/window8/8; cóT không đổi0/8, route8/8. Cùng chiều cả3workload | Giữ: dấu vết trực tiếp |
| H: handover liên tục | BỏH có2executiontrùng và2repeatedseq/run; cóH bằng0, cùng chiều hai boot | Giữ: loại dấu vết replay; không đồng nhất backend duplicate với replytrùng client |
| L: cache ICMP | CPU giảm mạnh; app/header/sequence không tốt hơn, p99 tăng thêm so control gần như ngang | Giữ trong tổ hợp ưu tiên theo ý user; công bố lợi ích tài nguyên và kết quả deception trung tính |
| Clock | ResidualTS giảm thật, rõ khi đi cùngL; chưa đo hiệu quả phân loại attacker | THL+Clock đã screening8/cell; userchốtgiữ trongfull |

## Số liệu two/sat (mean ± sample SD, N4/boot)

| Metric | Boot1 | Boot2 |
|---|---:|---:|
| CPU khôngL (%) | 53.23 ± 2.84 | 52.20 ± 1.49 |
| CPU cóL (%) | 3.02 ± 0.34 | 3.30 ± 0.28 |
| TS residual THL (ms) | 4.34 ± 0.54 | 4.54 ± 1.16 |
| TS residual THL+clock (ms) | 0.74 ± 0.69 | 1.00 ± 0.52 |
| TS residual TH khôngL (ms) | 0.71 ± 0.51 | 1.03 ± 0.46 |

Paired chênh p99−control, khôngL trừ cóL: boot1 +0.105ms (CI95% −1.037..1.246),
boot2 −0.085ms (−2.965..2.795). Rawp99 cóL cao hơn~4ms nhưng control cũng lệch
tương tự; không gọi chênh raw đó làL gây hại. Chưa chứng minh tương đương,
chỉ chưa thấy lợi ích attacker ởprofile này; không tăngload để ép L cóích.

Clock là dấu vết quan sát trênwire; không nói module vôích. Giảm vài ms chưa
được chuyển thành bằng chứng giảm tỉ lệ attacker nhận diện, và tổ hợp khôngL
chưa test. TH khôngL đã đạt8/8 app/route/header/repeatedseq đang đo; nosat vẫn
có residualTS vài ms. Không tuyên bố stealth tuyệt đối với mọiattacker.

## Baseline tái dựng trong trial

Đã thực sự chạy TCPcore tác giả+adapter theo bài, nhưng chưa làofficial.
Seq/nosat route8/8, fingerprint đổi8/8. Echo-ID có5/8run saiID (4reply/run lỗi)
dù nhận đủ250. Two/sat route đúng hai flow6/8; hai run khôngredirect không được
coi làstealthpass. Logical alert100/200 đạt3/8, controlbaseline7/8. Mọifailure
giữ trong bảng, không lọc để gần số bài. Hai run khôngalert córequest100 sau
64.6–158.7s từrequest1, vượt60s của rule: diagnostic đã đo, chưa quy hết thiếu
alert cho một nguyên nhân (cần tách physicalPSH/retrans và logicalID). Không sửa
rule/source để ép kết quả.

## Tổ hợp đã chốt và validation còn thiếu

User đãchốt **T+H+L+Clock**, đúng ứng viênClock đãtest8/cell. Vẫn chưa có bộ dò
để chuyển giảm residual thành bằng chứng giảm khả năng phát hiện của attacker.
Baseline giữ nguyên source/config. User đề nghịgom T+Clock vìcùngdấuvếtTCP
vàClockphụthuộcTS. Baablation chính: full−T* tắtcảmetadata/clock (H+L,
đãscreen8/cell); full−H giữT+Clock+L; full−L giữT+Clock+H. Hai nhánh sau
chưakiểmđúng tổhợpvớiClockbật. So THL/THL+Clock đãscreen dùngphântíchbổsung
trongnhóm, không cầnablationchínhthứtư. Đo cảfingerprint/window/missingTS và
clockresidual; mấtTS ởnoT* làunknownresidual, không0lỗi. Không quyhiệuứng cả
nhóm cho riêngClock hoặc coiT/Clock độclậpkhôngtươngtác.

Canonical `study.py`/configs đãcậpnhật theo quyếtđịnh: full bậtClock, noTransport
tắtcảhai, noH/noL giữClock. Baseline config/analyzer giữnguyên. Têncandidate
timestamp_clock trong rawscreeningcũ làTHL+Clock, còn nhãnfullcũ chỉTHL;
đọc snapshottrial đểphânbiệt, khôngđổi nhãnraw theo canonicalmới.

## Rà các cách đã thử trước — theo yêu cầu user

Chỉ đọc tài liệu hiện hành và README/raw summary trial được trỏ cụ thể; không
đọc archive. Số dưới là trial, không nhập vào official; câu “đã chọn official”
trong README lịch sử đã bị quyết định reset ngày2026-11-05 thay thế.

| Cách từng thử | Bằng chứng và giới hạn | Ý nghĩa với Exp1 hiện tại |
|---|---|---|
| ICMP proactive OVS + mirror IDS | Exp4 3cặp: control0/3 mở đượcTCP, treatment3/3 chức năng; RTT treatment151.711±0.029ms. Offered schedule giống nhưng actualrate khác; hostcost/DAQ chưa đủ | Tiền thânL; cần biết sẵn topology/nguồn, không thêm thành module song songL |
| ICMP reactive exact-flow cache + mirror IDS | Exp4 3nhánh×3: baseline/reactive RTT202.222/151.806ms; mọi nhánh đủTCP/alert/cut. ControllerCPU giảm nhưng actualrate1098→1996echo/s, lab/hostcost tăng, DAQunknown | ChínhL đang dùng; không coi số cũ là hiệu quả causal đã xác nhận trong Exp1 resourceprofile mới |
| ACK thật chuyển tiếp khi chờ clone, giữ payload | Exp2 3cặp:4→0 serverretrans/run;125reply đủ, RTTmax vẫn~3.9s do coldboot | Có ích ở clonewait. Exp1 clone=false nên không kích hoạt; không thêm làm ablation độc lập ở Exp1 |
| Sửa TSclock theo thời điểm SYN/ACK | Exp2 blocking−3.3…−4.6s→−2.8…−5.3ms; async bảnv1 lấynow bị+85…+108ms, bảnv2 lấySYN/ACK còn−1.0…+1.2ms, N3/arm | ChínhClock đã đưa vào pilot/screening Exp1; không dùng lại bảnv1 tính trùng |
| Bắt tay honey lúc alert thay lúccut | Trial Exp1 cũ ghi giảm overhead~4ms ởrequest101 | Đã có trong code tác giả, thuộcbaseline; không gắn nhãn đóng góp mới |
| Quiescent cut, pending-only replay, buffer; giữoptions/dịchTS/SACK/window | Có trong rebuild cũ; pilot23 rồi screening208 kiểm T/H bằng fingerprint, backendlog, echo-ID/repeatedseq | Đã gom vàoT/H, không đếm lặp thành kỹ thuật mới; chưa có stress riêng chứng minh mọi nhánh SACK/window |
| Đổi bộ phátICMP ping→hping→absolute-deadline | Giảm costgenerator, quét tải và kiểmDAQtốt hơn; actualrate/jitter khác giữa các bản | Cải tiến harness chung mọi nhánh, không là module đánh lừa chỉ cấp chofull |
| CRIU/VM migration, frontendrelay/OVS, fq/CAKE/BBR, schedulingMQTT | Các trial mã hóa có kết quả/tradeoff riêng, KS nhiều khi vẫnfail cảcontrol | ThuộcExp1_spe, không có bằng chứng để ghép trực tiếp vào Exp1 plaintext |

Nguồn cụ thể:
[proactive](../../results/trial/exp4/icmp_offload_20261026/README.md),
[reactive](../../results/trial/exp4/reactive_icmp_cache_20261026/README.md),
[ACK](../../results/trial/exp2/ack_during_clone_20261026/README.md),
[Clock v1/v2](../../results/trial/pipeline/p4_identity_20261030/README.md),
mục “Mạng / controller” của [findings](../findings.md).

Không tìm thấy module plaintext độc lập khác đã có bằng chứng mạnh hơn ngoài
T/H/L/Clock trong các tài liệu/trial trên. Đây là phạm vi đã rà, không tuyên bố
đã kiểm mọi file lịch sử. Các cải tiếncoldboot/snapshot/honeydata thuộcExp2/3,
không thêm vào Exp1 để tăng sốmodule. Giữ baseline–full và metric chung làm bảng
so sánh đầu tiên; ablation chỉ phân rã đóng góp sau khi fullđượcchốt.

Baseline không phụ thuộc lựa chọn module, ưu tiên chạy official độc lập:
6case×20=120primary,120matchedcontrols và40echo/probe-controls, tổng280fresh run.
Không nhập trial vàoNofficial; failuremethod/detector vẫn làkếtquả chính. Protocol:
[baseline_protocol.json](../../experiments/exp1/baseline_protocol.json).

[Verification](../../results/trial/exp1/module_screening_20261105_boot2/review/verification.json),
[run metrics](../../results/trial/exp1/module_screening_20261105_boot2/review/runs_by_boot.csv),
[mean/SD/rates](../../results/trial/exp1/module_screening_20261105_boot2/review/summary_by_boot.csv),
[pairedCI](../../results/trial/exp1/module_screening_20261105_boot2/review/paired_by_boot.csv),
[failures](../../results/trial/exp1/module_screening_20261105_boot2/review/observed_failures.csv),
[alert diagnostic](../../results/trial/exp1/module_screening_20261105_boot2/review/baseline_alert_diagnostics.csv),
[figure](../../results/trial/exp1/module_screening_20261105_boot2/review/module_screening.png).
Rerun: python -m experiments.exp1.report_screening --root results/trial/exp1/module_screening_20261105_boot2.
