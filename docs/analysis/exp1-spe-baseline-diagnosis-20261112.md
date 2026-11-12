# B1 baseline: ngưỡng, nguyên nhân H2 và cách chạy lại — 2026-11-12

User xác nhận: **giữ B1 CRIU làm baseline tái dựng; đo KS thực tế, không dùng
KS làm ngưỡng đạt**. Không chạy literal TCP core thay B1; không ép số Table2.
Điều này thay yêu cầu detection≤0,15 trong protocol cũ, giữ sampling/calibration.

## “Đạt” so với gì?

Smoke so B1 redirect với **matched control không redirect**, cùng protocol,
workload/profile, cùng cửa sổ20s từ handover_done tính theo offset đầu flow.
ΔRTT=medianRTT(B1)−medianRTT(control); ΔTh%=100×(ThB1/Thcontrol−1).
Không phải so B1 trực tiếp với từng giá trị tuyệt đối trong Table2.

PDF§4.2.3,tr11 tự nêu budget tăngRTT≤3ms, giảmTh≤2%, retrans<0,2%;
paper ghi SSH/H2/MQTT p=.11/.14/.18. Rebuild dùng |ΔTh|≤2%; analyzer
RTT kiểm signedΔ≤3ms. “Pre=control riêng” là quy ướcN14, vì paper không
công bố chi tiết cửa sổ/estimator. Do đó không thể gọi pass này là tái lập
chính xác Table2. [Định nghĩa từPDF](../paper/measurement-clarifications.md).

Baseline có outcome trượt vẫn phải giữ; không điều chỉnh phương pháp/cửa sổ
hoặc retry đến khi qua budget. Chất lượng vận hành/source/artifacts là điều kiện
hợp lệ, khác với kết quả hiệu năng của phương pháp.

## Lỗi analyzer đã xác nhận: highwater không đồng nghĩa byte đã nhận

`wire.py` cũ coi packet bắt đầu dưới seq cao nhất là retransmission.
Ví dụ seq1000,3000,2000, mỗi packet1000byte: packet2000 chỉ lấp lỗ,
không lặp byte. Testregression chạyRED:0 mongđợi nhưng trả33,333%;
sửa bằng union các dải byte đã quan sát, testGREEN; giữ unwrapseq/resegmentation.

Replay cùng raw smoke H2:

| Bộ đếm | B1 | Control |
|---|---:|---:|
| Packet dưới highwater | 796/85524=0,931% | 30/85865=0,035% |
| Packet thực sự chồng dải byte đã thấy | **0** | **0** |
| Byte lặp tại tap | **0** | **0** |

Vậy số0,931%/0,035% trong report trước là **out-of-order**, không chứng minh
retrans. Đính chính: smokeH2 không trượt retrans theo overlap tại tap;
chỉ còn trượt budgetTh. Không loại trừ retrans bị mất ở upstream trước tap,
hoặc packet capture thiếu; số đo chỉ mô tả quan sát tại attacker.

[Replay và sourcehash](../../results/trial/exp1_spe/baseline_diagnosis_20261112/offline_diagnosis.json),
[wire đã sửa](../../results/trial/exp1_spe/baseline_diagnosis_20261112/smoke_wire_corrected.json).
Không ghi đèPCAP/metrics/wire frozen của smoke. Số retrans từ phiên bảnhighwater
ở report trial khác cần kiểm lại trước khi dùng; chưa tái phân tích raw lịch sử.

## H2 throughput: thiệt hại nằm trong5s đầu

Chỉ phân rã offline cùng PCAP; **không thay cửa sổprimary20s**:

| Khoảng từ handover_done | B1 Mbit/s | Control Mbit/s | ΔTh |
|---|---:|---:|---:|
| 0–1s | 34,545 | 49,730 | −30,535% |
| 1–5s | 48,297 | 49,733 | −2,887% |
| 5–20s | 49,733 | 49,733 | 0% |
| Primary0–20s | 48,687 | 49,733 | **−2,104%** |
| 20–40s | 49,733 | 49,734 | −0,002% |

Thiếu20,928Mbit≈2,616MB trong20s; toàn bộ thiếu hụt đo được nằm ở5s đầu.
0,1–0,5s có2155packet524byte so mode1448 bình thường. Hỗ trợ cơ chế
transient sauCRIU, không phải bằng chứng mấtthroughput kéo dài.
CRIUrestore log ghi MSSclamp1460 và restore sendqueue1280032byte;
**MSSclamp không đồng nghĩa actual snd_mss**. CRIU dùngTCP_REPAIR phục hồi
queue/seq và options thương lượng; [tài liệuCRIU](https://criu.org/TCP_connection).
Chưa cósockettrace trongsmoke để quy cụ thể cwnd/mss/queue hoặc chứng minh
toàn bộ thiệt hại do một yếu tố.

H2controlRTT200,771ms, B1 200,545ms: nền đã cao hơn paper154,9ms;
không thể quy≈46ms này choCRIU. Knownqueue/shaping trongrebuild có thể góp phần,
chưa xác nhận trênlượt này. Không đổi shaper để ép RTTTable2.
H2CPUcontrollermean≈62,8%control/62,3%B1, không có bằng chứng CPU luôn100%;
RAMavailable>10GiB,swapoutH2=0,clock realtime−raw span≈1,1–1,2ms.
Không loại trừ tải/queue ngắn hạn từ các số trung bình.

Restorelog có lỗi xóaiptables rule ở honey saudump trongnetns victim;
cùngrestore vẫn báosuccess. Khácnamespace là giả thuyết về lỗi xóa,
cầnsnapshotnetfilter để kiểm; không mặc định đây là nguồn ΔTh.
Mininetwarningresource-limit có6/6;sourcefixLimits gom nhiềuRLIMIT/sysctl
vào mộttry/except, chưa biết lệnh nào lỗi. Không sửa hostsysctl dựa warning.

## KS: những gì đã thử, không lặp tìm pđẹp

Đã đọc lại [sampling audit](ks-sampling-audit-20261027.md),
[fresh confirmation](ks-fresh-confirmation-20261027.md),
[root-cause](ks-root-cause-20261030.md), [bài học](../lessons-learned.md).

- D khớp ECDF độc lập; exact/asymp không giải thích lệch chính.
- Sampling/pre-post/timehorizon đổi kết luận; paper thiếu định nghĩa để chọnduynhất.
- Every-window chịu đa kiểm định; control-repeat cũngfail; jitterµs/ties/
  nonstationarity khiến p nhỏ mà chưa quy được riêng choredirect.
- Không đổi C-state/governor, precision hoặc chọn window theo p.

Giữ `ks_protocol.json`:500IPI đầu sauhandover/controlcùngoffset, D vàSciPyp
thamchiếu; empiricalp/detection/Wilson khi≥6control/ô. **Không pass/failKS**;
N1 hiện tại empiricalp=N/A, không gọi giá trị này là KS tácgiả.

## Source gốc và baseline được chọn

Kiểm lại GitHubmain trực tiếp: README và hai thư mụcTCPmigration;
không harnessTLS/H2/MQTT/KS. [Repo](https://github.com/pedrobeltranl/Reacting-through-Deception-TCP-Stealth-Redirection-to-on-demand-Honeypots),
[receipt tree](../../results/trial/exp1_spe/baseline_diagnosis_20261112/upstream_tree_receipt.json).
Pin gốc `e4e3eb16061c59fd780274b41919caefa17def61`/5SHA đãverified,
nhưng B1 dùng engine rebuild+CRIU ngoài bài, không dùng authorTCPcore.
User đã chọn giữB1 khi làm rõ khác biệt này.

## Feedback loop và bước chạy lại

Fixture smokeH2+hai kiểmabsΔTh≤2/retransoverlap<0,2 đủreplayoffline:
trướcfix FAIL cảhai, sau fix FAIL chỉTh. Regression command:

```bash
/home/odixe/Tools/miniconda3/envs/rcd/bin/python -B -m pytest -q tests/test_exp1_spe_analysis.py -k retransmits
```

Suite317PASS saufix. Không sửa B1/controller/workload. Probe tiếp chỉmộtcặpH2:
[protocol](../../results/trial/exp1_spe/baseline_diagnosis_20261112/protocol.json),
`lab/exp1_spe_tcp_diagnostic.py` quan sátss/tc/route/sysctl/netfilter ởcảhai nhánh.
KhôngMSS/MTU/cwnd/tuningKS; guard/profile giữ. Observer thêmoverhead nên làtrial
chẩnđoán, không gộp vào baseline chính thức.

Probe2run đãhoàn tất/audit43PASS. [Report vàhình](../../results/trial/exp1_spe/baseline_diagnosis_20261112/REPORT.md):
actualMSS1448→524 giữ451sample/PMTU1500,Th−49,453%;cwnd×MSS/RTTkhớp≈25Mbit/s,
queue1000packet códrop3734so235control. Kernelretrans cóthật nhưngtap0overlap,
phùhợpmấtpackettrướctap. Khôngsuy0tạitaplàkhôngretransupstream.
NetfilterCRIUrulescòntạivictim/counter0,honeyempty;khôngcóbằngchứngrulechặn honey.

UserchọnNgiốngExp1→20/cell,3proto×B1/control×20=120fresh.
[Protocol](../../experiments/exp1_spe/baseline_protocol.json)/
[launcher](../../experiments/exp1_spe/baseline_campaign.py) khóa;khôngobserver/
MSS/MTU/queueintervention,giữoutcomes/KSdescriptive. Thay đổi analyzer sauprobe
chỉbỏKSkhỏipasscriteria,numericalmetricsgiữ;320testsPASS.
Trạng thái/job baseline120 ở [handover](../operation/handover.md).
