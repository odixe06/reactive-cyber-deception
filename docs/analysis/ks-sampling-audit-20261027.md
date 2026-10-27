# Audit KS: điểm đo, hai mẫu, 500 IPI, D và p-value

## Kết luận

Chưa thấy lỗi công thức KS D: 65,458 phép tính native và
20,779 phép tính VM khớp ECDF độc lập, sai số tối đa
1.11e-16. Đây là tính lại
trên **30 lượt mạng native/proxy và 36 lượt VM/WSL**, giữ riêng hai cohort;
không tăng số lần lặp thực nghiệm. Audit quanh sự kiện thêm
41,350 phép tính.

Cách dựng hai mẫu ảnh hưởng mạnh tới p. PDF không đủ để xác định duy nhất cách tác
giả đã dùng. Không chọn cách vì p gần Table 2. Một số lượt VM còn khoảng ngắt thật
khoảng 0,7 s tại chuyển hướng; thay sampling không làm mất gián đoạn này.
Mọi phép tính mới giữ trong trial; primary và official giữ nguyên.

## Năm câu hỏi: điều đã biết và chưa biết

| Câu hỏi | Rebuild hiện hành | Bài công bố |
|---|---|---|
| Đo ở Attacker hay Victim? | `a1.pcap`, interface Attacker; chọn TCP connection dài nhất | RTT/throughput/retransmission đo phía Attacker; không đặc tả riêng tap IPI. Dùng Attacker cho IPI là suy luận, chưa được tác giả xác nhận |
| Hai mẫu là trước/sau redirect? | **Không**: redirect so control chạy riêng, cùng offset từ đầu flow; đoạn 20 s sau `handover_done` | Không định nghĩa rõ trước/sau, hai cửa sổ kế tiếp hay control riêng |
| 500 IPI mỗi mẫu hay tổng? | **500 mỗi mẫu**, cần 501 packet/đoạn; block rời, bước 500 | Chỉ ghi “every 500 inter-packet intervals”; chưa xác định mỗi mẫu/tổng/nhịp test |
| KS statistic là gì? | Khoảng cách lớn nhất giữa hai ECDF; từng cửa sổ có D riêng | Không công bố D hoặc thuật toán triển khai |
| P-value tính thế nào? | SciPy 1.17.1, `ks_2samp`, hai phía, `method="auto"`; n=m=500 chọn exact nếu tính thành công | Không công bố thư viện, phiên bản, method, alternative hoặc cách tổng hợp |

Nguồn: [PDF §4.2.3, tr.11](../../1-s2.0-S138912862600215X-main.pdf#page=11),
[đối chiếu câu chữ và phần bỏ ngỏ](../paper/measurement-clarifications.md).
Repo tác giả được kiểm ngày 2026-10-27 chỉ có TCP migration/README, không có
benchmark KS/TLS trong [tree đã lưu](../../results/trial/exp1_tls/ks_sampling_20261027/author_tree.json).
Bài báo ghi p SSH/H2/MQTT là .11/.14/.18, không ghi ba D tương ứng.

## Công thức và quy trình tái lập

1. Chọn flow, tap, chiều và loại packet **trước khi xem p**. Primary dùng bulk:
   c2s cho SSH/MQTT, s2c cho H2; giữ cả ACK thuần trong chiều đó.
2. Chọn đoạn thời gian. Với primary, offset r = thời điểm `handover_done` trừ
   timestamp đầu flow redirect. Control dùng cùng r tính từ đầu flow control;
   lấy packet trong [r,r+20 s] ở mỗi flow.
3. Với timestamp ticks q và độ phân giải R, IPI_i = (q_(i+1)−q_i)/R.
   Trừ số nguyên trước rồi đổi giây; không trừ trực tiếp hai epoch float lớn.
   501 packet tạo 500 IPI; không đưa interval bắc qua ranh giới pre/post vào hai mẫu.
4. Với mẫu A có n IPI, B có m IPI: F_n(x) = số A_i≤x chia n;
   G_m(x) = số B_j≤x chia m. **D = max_x |F_n(x)−G_m(x)|**, xét hợp các giá trị
   quan sát của A/B, xử lý ties bằng ECDF phải (`searchsorted(..., side="right")`).
   D nằm [0,1], không có đơn vị; đổi cả hai mẫu từ giây sang µs không đổi D.
5. P hai phía là xác suất dưới H0 thu được **D≥D quan sát**, với cỡ mẫu n,m.
   “Exact” dùng phân phối null hữu hạn của KS hai mẫu; không phải `p=1−D`,
   không phải một mẫu KS so phân phối chuẩn, không nhân đôi tail của D tuyệt đối.
   Mô hình chuẩn giả định hai mẫu độc lập từ cùng phân phối liên tục.
6. Primary chia các block đầy đủ 500, giữ mọi cửa sổ; báo D, p từng cửa sổ,
   p_min/p_median và số trượt. Quy ước đã chốt là **mọi p>.10**. Mean/median p
   không tự trở thành p-value của kiểm định toàn cục.

Call tương đương hiện hành:

```python
ks_2samp(ipi_a, ipi_b, alternative="two-sided", method="auto",
         axis=0, nan_policy="propagate", keepdims=False)
```

Runtime: Python 3.11.17, NumPy 2.4.6, SciPy
1.17.1; signature và source SHA trong
[validation.json](../../results/trial/exp1_tls/ks_sampling_20261027/validation.json).
Installed source đặt `MAX_AUTO_N=10000`; auto thử exact nếu max(n,m)≤10000,
fallback asymp khi thất bại kèm warning. Với hai phía, nhánh asymp của phiên bản này
là `kstwo.sf(D, round(n*m/(n+m)))`. Chuỗi giới hạn
`2*sum((-1)**(k-1)*exp(-2*k*k*z*z))`, z=D*sqrt(n*m/(n+m)), chỉ là chẩn đoán
riêng trong audit, không thay exact. Với n=m=500, n_eff=250.
Nguồn: [SciPy source v1.17.1](https://github.com/scipy/scipy/blob/v1.17.1/scipy/stats/_stats_py.py),
[API docs hiện hành v1.18](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.ks_2samp.html).
Tên exact không đảm bảo p được hiệu chuẩn đúng cho IPI phụ thuộc hoặc timestamp ties.

## D và p thực tế: cùng PCAP, khác hai mẫu

Ví dụ H2 GSO1, tap Attacker, bulk TCP:

| Cách dựng hai mẫu | D | P / kết quả |
|---|---|---|
| Primary redirect/control, block 500 sau completion | min/median/max = 0.034/0.082/0.254 | p_min=1.41698e-14; 96/171 cửa sổ trượt |
| 500 IPI ngay trước/sau completion, cùng flow | .040 | .819151; chỉ **một** phép thử |
| 500 IPI ngay trước/sau alert, cùng flow | .044 | .718919; chỉ **một** phép thử |
| Baseline cố định trước alert so mọi block 500 sau completion trong 20 s | Từng D trong event_tests.csv | 19/171 trượt, p_min≈5.293e-6 |

Control placebo của hàng cuối cũng trượt 7/171 và 56/170 cửa sổ. Một cửa sổ pre/post
đạt không chứng minh toàn bộ timing bất biến; chưa tách được riêng tác động migration
khỏi biến thiên nền bằng một lượt H2. Chi tiết D/p và coverage ở
[event CSV](../../results/trial/exp1_tls/ks_sampling_20261027/event_tests.csv).

MQTT NODELAY chỉ có khoảng 138–145 bulk packet trước completion, cả hai chiều
234–249 packet: thiếu cả 501 packet cho 500 IPI và 251 packet cho 250 IPI.
SSH VM cũng thiếu pre500 trong các lựa chọn liên quan. Ghi **N/A**;
không padding, ghép flow hoặc âm thầm giảm N. Muốn đo pre500 cần workload/baseline
mới; benign prefix rồi mới arm IDS là kỹ thuật ngoài bài, **chưa chạy**.

## Kích thước và cách chia mẫu có cứu được kết quả không?

Bảng: **số lượt đạt mọi cửa sổ / số lượt đủ mẫu; cửa sổ trượt / tổng cửa sổ**.
250/mẫu diễn giải 500 IPI tổng hai mẫu; 499/mẫu diễn giải 500 packet;
1000/mẫu chỉ là sensitivity. Số test đổi theo N, không so fail count đơn thuần.

| Cohort/arm | 250/sample | 499/sample | 500/sample | 1000/sample |
|---|---|---|---|---|
| packet_baseline | 0/1; 239/343 fail | 0/1; 133/172 fail | 0/1; 130/171 fail | 0/1; 69/85 fail |
| single_segment | 0/1; 68/343 fail | 0/1; 88/172 fail | 0/1; 96/171 fail | 0/1; 72/85 fail |
| packet_return | 0/1; 328/342 fail | 0/1; 171/171 fail | 0/1; 171/171 fail | 0/1; 85/85 fail |
| single_segment_return | 0/1; 159/342 fail | 0/1; 88/171 fail | 0/1; 85/171 fail | 0/1; 49/85 fail |
| mqtt_nagle_control | 2/3; 1/24 fail | 3/3; 0/12 fail | 3/3; 0/12 fail | 2/3; 1/6 fail |
| mqtt_nodelay | 2/3; 7/33 fail | 1/3; 5/18 fail | 2/3; 3/15 fail | 2/3; 2/6 fail |
| official_vm_ssh | 0/6; 348/388 fail | 0/6; 177/191 fail | 0/6; 176/191 fail | 0/6; 91/95 fail |
| official_vm_h2 | 0/6; 259/466 fail | 0/6; 152/231 fail | 0/6; 164/231 fail | 0/6; 87/113 fail |
| official_vm_mqtt | 4/6; 2/48 fail | 4/6; 2/24 fail | 4/6; 2/24 fail | 4/6; 2/12 fail |

![Độ nhạy theo sampling](../../results/trial/exp1_tls/ks_sampling_20261027/sampling_sensitivity.png)

Các control/placebo dùng lại flow, không phải lượt mạng độc lập mới. Time-aligned,
raw-global, random, adjacent và các selector được báo đầy đủ trong
[matrix CSV](../../results/trial/exp1_tls/ks_sampling_20261027/sensitivity_matrix.csv),
[native CSV](../../results/trial/exp1_tls/ks_sampling_20261027/groups.csv),
[VM CSV](../../results/trial/exp1_tls/ks_sampling_20261027/official_groups.csv).
KS trên mean/median block 500 đổi đối tượng quan sát, không còn raw IPI của bài;
không dùng cách này để công nhận đạt.

## Vị trí đo và chất lượng timestamp

Cùng H2 GSO1, 500 IPI/mẫu, redirect/control:

| Tap | Cửa sổ trượt/tổng | D_median |
|---|---|---|
| attacker | 96/171 | 0.082 |
| frontend | 21/171 | 0.056 |
| server_union | 170/174 | 0.482 |
| victim_only | 0/0 | Không đủ mẫu |
| honey_only | 0/0 | Không đủ mẫu |

Frontend/server chỉ là sensitivity của kiến trúc relay ngoài bài. `server_union`
ghép h1+h2 theo wallclock cùng host, không phải một tap Victim liên tục.
Victim dừng phục vụ sau transfer không cung cấp được mẫu post500. Không đổi sang
điểm nội bộ chỉ vì p tốt hơn; góc nhìn Attacker vẫn phù hợp mục tiêu phát hiện timing.

Khi gộp hai chiều theo thứ tự record PCAP, 25 tập chọn có IPI âm trong
cửa sổ 20 s, tối đa 147 IPI âm/tập,
nhỏ nhất -32 µs. Không xác nhận nguồn đảo
thứ tự chỉ từ PCAP; không quy thành clock jump khi monitor không thấy jump.
Audit sắp timestamp ổn định, **giữ mọi packet/ties**, không lọc khoảng âm:

- Chiều bulk: 6,758 phép tính,
  0 đổi quyết định; mọi D giữ nguyên.
- Hai selector gộp chiều: 16,083
  phép tính, 4 đổi quyết định.
- Sắp thứ tự không hiệu chuẩn độ chính xác timestamp. Time-aligned cần timestamp
  đơn điệu để dùng binary search; những biến thể VM không thỏa được ghi N/A,
  không chạy `searchsorted` trên dữ liệu chưa sắp. Primary bulk không bị ảnh hưởng.

[Toàn bộ đối chứng thứ tự](../../results/trial/exp1_tls/ks_sampling_20261027/time_order.json).

## Công thức p hay giả định null?

Exact/asymp đổi **0/1422**
quyết định primary native (gồm redirect/control và repeat control).
Epoch float cũ so integer ticks đổi **2/446** cửa sổ VM, không đổi quyết
định cả lượt. Cả 18 p_min official khớp phép trừ float cũ; p_min corrected của H2 r6
khác nhưng cả hai vẫn rất nhỏ. CSV lịch sử giữ nguyên. Hai chi tiết số học này
không giải thích phần lớn sai lệch.

Known-null mô phỏng: mỗi mô hình 2000 cặp, mỗi mẫu 500, cùng phân phối biên ở hai series.

| AR1 rho / mô hình | False positive tại p≤.10 | CI95 |
|---|---|---|
| -0.5 | 2.30% | [1.69, 3.06]% |
| 0 | 8.50% | [7.31, 9.81]% |
| 0.5 | 31.40% | [29.37, 33.49]% |
| 0.9 | 78.10% | [76.22, 79.90]% |
| IID 10 values/ties | 4.15% | [3.32, 5.12]% |

AR1 chỉ kiểm cơ chế, **không chứng minh PCAP có đúng rho đó**. Tương quan âm/dương
và ties hiệu chuẩn p khác nhau. Equal500 có grid D=1/500; critical D=.078,
xác suất reject IID liên tục hữu hạn là
0.095465
ở nominal .10; CI rho0 bao phủ mức hữu hạn này.

Block permutation trên 60 cửa sổ IDs 0/giữa/cuối khóa trước, D giữ nguyên:

| Block IPI | p≤.10 /60 | Đổi quyết định so standard |
|---|---|---|
| 1 | 27/60 | 4 |
| 5 | 36/60 | 13 |
| 25 | 33/60 | 12 |
| 100 | 30/60 | 15 |

Block100 có 252 cách gán, duyệt đủ; block khác dùng 999 lần Monte Carlo, seed cố
định, +1 correction. Tail `Dperm>=Dobs`, không nhân đôi D hai phía lần nữa.
Exchangeability/stationarity vẫn là giả định; block lớn giảm power. Không chọn
block vì cho pass. [Chi tiết](../../results/trial/exp1_tls/ks_sampling_20261027/permutation.json).

Nếu giả sử các test độc lập theo IID liên tục, xác suất mọi 171 p vượt .10 khoảng
3.54e-08; **không phải
xác suất của PCAP thực**. Nó chỉ minh họa khác biệt giữa mọi cửa sổ đạt và một p
đại diện. Ví dụ hai mẫu cùng mean=median=1 vẫn có D=.5,
p=3.57e-57.
RTT/throughput trung bình đạt không kéo theo cùng phân phối IPI.

## Có suy được method từ Table 2 không?

Kiểm toàn bộ grid D cho equal250/499/500, exact/asymp/chuỗi giới hạn; giữ numerical
warnings. Nếu giả định **một test, equal500, hai phía, exact, làm tròn hai chữ số**,
p=.11 có thể từ .111368; .14/.18 không xuất hiện trên grid làm tròn đó.
**Không chứng minh bài sai:** Table nói kết quả tổng hợp; N, aggregation, alternative
và quy tắc số học chưa công bố. Không suy thư viện từ p gần nhất hoặc chọn mean p
để khớp. [P-grid và giả định](../../results/trial/exp1_tls/ks_sampling_20261027/p_grid_compatibility.json).

## Lựa chọn và bước tiếp

Bám phần có nguồn: raw IPI, KS hai mẫu, công bố rõ cỡ mẫu/nhịp test và từng cửa sổ.
Attacker và two-sided là lựa chọn có lý do, chưa phải tham số tác giả xác nhận.
**Chưa có đủ thông tin để chọn duy nhất 500/mẫu hay 500/tổng, pre/post hay control.**
Giữ các diễn giải trong trial; giữ primary để so hồi quy. Không thay min p bằng
median, giảm ngưỡng hoặc chọn cửa sổ tốt để gọi đạt bài.

Đánh giá hiệu ứng chuyển hướng nên bổ sung pre-alert/post-event cùng flow khi đủ
mẫu, control/placebo, khoảng ngắt chạm transition và effect D. Chốt thiết kế trước
lượt mới. Tách biến thiên nguồn, đường đi và migration trước thêm cơ chế state.
GSO1 đã bỏ burst nhưng chưa giải quyết KS; NODELAY giảm echo-wait, chưa giải quyết
KS; hai shaper đồng tốc thêm queue. Cải tiến pipeline tiếp theo phải dựa trên
[bản đồ lý thuyết và bằng chứng](pipeline-improvements-20261027.md).

## Artefact và tái lập

17 PCAP control thiếu đã khôi phục: metadata/event hash khớp, 18/18 control PCAP
khớp SHA backup. Chỉ đọc 7 chunk đã xác minh, dừng khi đủ file; không tải hết archive
hoặc ghi đè file có sẵn. [Receipt](../../results/trial/exp1_tls/ks_sampling_20261027/restore_report.json).
Công cụ, tham số, từng kỹ thuật đo bổ sung và lệnh chạy ở
[trial README](../../results/trial/exp1_tls/ks_sampling_20261027/README.md).
Số cửa sổ/mô phỏng không thay số lượt mạng độc lập. Official không đổi.
