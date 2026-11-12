# Pilot tổ hợp full — 2026-11-10

Trial độc lập, không nhập N official. User cho bắt đầu full; kiểm các tổ hợp
noH/noL+Clock còn thiếu trước freeze. Dùng runner hiện hành `--stage pilot`:
23 lượt/N1, không sửa source method/harness/config/metric. Full, noT*, noH,
noL, baseline: mỗi nhánh seq/nosat/paper, two/sat/paper, seq/nosat/echo-ID.
8 controls: 3 two/sat, 3 one/nosat, 2 echo seq/nosat. Control one/nosat là
smoke có sẵn, không coi matched seq control để kết luận timing seq.

Prelaunch actual policy/CPU-RAM-IRQ/rootpartition/budget/images PASS;
283 tests PASS. `prelaunch_receipt.json` giữ kernel/boot/images và SHA report
baseline để truy nguyên. Runner freeze source/plan trong manifest riêng.

Lỗi vận hành/harness: dừng lần đầu, không retry; giữ raw. Lỗi phương pháp/
ứng dụng/detector: giữ outcomes, không dùng để loại lượt hoặc chạy lại tới pass.
Completion marker chỉ chứng minh runner hoàn tất, còn cần audit raw/SHA/coverage/
DAQ/CLI/allocation/outcomes. N1 không xác nhận lợi ích, không loại module chỉ
bằng pilot. Sau audit: freeze và full fresh20/cell, so baseline, rồi ablation
để đánh giá đóng góp. Chỉ giữ module có lợi đo được, báo cả tradeoff/hồi quy.

## Audit hoàn tất 2026-11-10

23/23 raw/metric recompute khớp;57SHA đúng tại audit trước sửa scheduler mới;
0operationalexclusion,CLI/config/images/resources/policy/IRQ/budget đúng,
DAQknown/drop0,capture/IDS protected đủ,PPSđạt. Maxclockstep0,2141ms.
[audit](audit.json),[metric tính lại](audit_recomputed_metrics.csv),
[script](audit_pilot.py). Script kiểm current source tại thời điểm audit;
scheduler sau audit được thêm stagefull, snapshot pilot giữ nguyên.

Full3/3route/alert, không thiếuID/replay/RST,echo250/250 đúng. NoH3lượt đều
2requestnhậndư và2repeatedseq;noT*3lượt đều đổi fingerprint. two/satCPU
full3,57%,noL62,06%,baseline99,56%; chỉ N1, không kết luận causal cuối.
Baselinepaperseq thiếu2ID,p99=333,80ms;full157,48ms nhưng pilot thiếu
matchedseqpapercontrol, không diễn giải thành hiệu quả timing đã xác nhận.
Baselineecho lần này đạt; không phủ nhận lỗi15/20 ở campaignbaseline280.
