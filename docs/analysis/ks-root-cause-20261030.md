# Vì sao KS Table 2 chưa đạt — phân tích nguyên nhân 2026-10-30

Phân tích offline trên 18 PCAP H2 mới ([h2_loadcalibration](../../results/trial/exp1_tls/h2_loadcalibration_20261027/README.md)),
không chạy mạng mới. Script: `scripts/audit_ks_root_cause_20261030.py`,
`scripts/audit_ks_jitter_mechanism_20261030.py`; dữ liệu/CSV ở
[trial](../../results/trial/exp1_tls/ks_root_cause_20261030/README.md). Đọc kèm
[audit KS](ks-sampling-audit-20261027.md) và [fresh confirmation](ks-fresh-confirmation-20261027.md):
công thức D, exact/asymp, độ phân giải và block permutation đã được loại trừ là nguyên nhân chính.
Primary và official **không đổi**.

## Kết luận ngắn

Thất bại KS là kết quả của **ba lớp chồng lên nhau**. Không lớp nào do riêng cơ chế redirect:

1. **Đa kiểm định (cấu trúc tiêu chí).** Primary yêu cầu *mọi* cửa sổ 500 IPI trong 20 s
   có p>.10. Dưới null IID lý tưởng, mỗi cửa sổ vẫn trượt ~9.55% (lưới D hữu hạn), nên
   P(đạt) = 0.9045^K. Số cửa sổ K theo tốc độ gói: MQTT ~4, SSH ~32, H2 ~38 (VM) đến 171 (native).
   Dự báo P(đạt) = 0.67 / 0.041 / 0.021 / 3.5e-8. Official đo được 4/6, 0/6, 0/6, khớp thứ tự và
   độ lớn. MQTT "đạt" chủ yếu vì có ít cửa sổ.
2. **Không dừng (non-stationarity) theo thời gian.** Cùng một flow không có sự kiện, tỉ lệ trượt
   tăng đơn điệu theo khoảng cách hai block: 7.2% (0.11 s) → 11% (0.23 s) → 16–17% (~1 s)
   → 21% (3.9 s) → 24% (10 s). Hai run khác nhau (control vs control) trượt **30%**. Primary so
   *hai run khác nhau*, nên cả khi không có redirect nó vẫn ở mức ~30%, cao hơn null ~3 lần.
3. **Cơ chế vật lý: jitter µs của host trên IPI đã được pace.** FQ+GSO1 làm IPI gần như hằng
   số 233 µs (=1514 B·8/52 Mbit/s): 86% IPI ở frontend và 65% ở Attacker nằm trong ±1 µs
   quanh mode. KS khi đó thực chất so **phân phối jitter cỡ µs**. D tương quan với chênh tỉ lệ
   IPI ở mode (Spearman .81) và chênh độ lệch tuyệt đối (.61), gần như không theo tốc độ (.09).
   Tỉ lệ trượt theo quartile chênh jitter: 1.9% / 3.6% / 11.5% / **43.8%**.

Redirect có để lại dấu vết thật ở **frontend** (pre/post trượt 23% so với control ~9–11%).
Ở tap Attacker, dấu vết này bị nền ~23–33% che khuất: redirect-vs-control 28.8% không lớn hơn
control-vs-control lặp 32.8%.

## Bằng chứng theo từng lớp

### Lớp 1 — xác suất đạt "mọi cửa sổ"

| Giao thức (official VM) | Cửa sổ/run | P(đạt) dưới null IID | Đo được |
|---|---|---|---|
| MQTT | ~4 | 0.67 | 4/6 |
| SSH-in-TLS | ~32 | 0.041 | 0/6 |
| HTTP/2 | ~38 | 0.021 | 0/6 |
| H2 native 52 Mbit/s | 171 | 3.5e-8 | 0/6 (cohort 18 run) |

Ngay cả khi mỗi cửa sổ trượt đúng 7.2% như hai block liền kề trong cùng flow, H2 native vẫn
chỉ đạt với xác suất 2.8e-6. **Không pipeline nào đạt được tiêu chí này ở H2/SSH** khi số
cửa sổ lớn, trừ khi tiêu chí được hiệu chỉnh đa kiểm định. Bài chỉ công bố một p mỗi giao thức
(.11/.14/.18), tức nhiều khả năng là một phép thử hoặc một giá trị tổng hợp; chưa xác định được
(xem [measurement clarifications](../paper/measurement-clarifications.md)).

### Lớp 2 — đường cong theo khoảng cách (cùng flow, không sự kiện, 12 flow)

| Khoảng cách | Attacker trượt | Frontend trượt |
|---|---|---|
| 0.11 s (liền kề) | 7.2% | 8.3% |
| 0.23 s | 11.1% | 8.9% |
| 0.92 s | 16.8% | 9.8% |
| 3.9 s | 21.0% | 11.3% |
| 10.2 s | 23.9% | 11.5% |
| Khác run (cùng index) | **29.9%** | 19.2% |

Frontend gần như dừng (≈ mức null 9.5%). Phần không dừng chủ yếu được **thêm trên đường từ
frontend tới Attacker** (OVS + netem 150 ms + softirq/timer). Ghép cùng packet (khớp seq/len,
99.6% packet): jitter đường đi a1−front có p50 4–12 µs, p99 15–33 µs. P90 theo cửa sổ 0.5 s
dao động 4–29 µs với ACF1 tới .94, tức có các "chế độ" kéo dài nhiều giây.

### Lớp 3 — KS đo jitter µs, không đo tốc độ

| Tap | Trung bình \|IPI−mode\| | IPI trong ±1 µs của mode | Spearman D~Δ(tỉ lệ ở mode) | D~Δmean |
|---|---|---|---|---|
| Attacker | 2.42 µs | 64.8% | .81 | .09 |
| Frontend | 0.94 µs | 86.1% | .72 | .07 |

Thử chẩn đoán chuẩn hóa IPI theo mean block cho kết quả trượt 87–96%. Lý do: IPI là số nguyên
µs có rất nhiều giá trị trùng (ties), chia cho mean khác nhau làm các nguyên tử lệch nhau.
**Không dùng** phép biến đổi này; ghi lại để tránh lặp lại.

## Giả thuyết nguồn jitter cần kiểm tiếp (chưa xác nhận)

Host đo là laptop i5-12500H: lõi lai P/E, `intel_pstate` governor `powersave` (EPP
balance_performance), C-state tới C10 với exit latency 170–230 µs, tức **cùng bậc với IPI 233 µs**.
Giấc ngủ/thức của CPU xử lý netem watchdog/softirq và thay đổi tần số có thể tạo các chế độ jitter
kéo dài nhiều giây như quan sát được. Đây là giả thuyết; PCAP không chứa trạng thái C-state.

Phép thử phân biệt bằng đổi cấu hình nguồn điện host (C-state/governor) **đã bị user loại
2026-10-30** vì không phải mục tiêu dự án ([decisions](../decisions.md)). Giả thuyết giữ ở trạng
thái **chưa kiểm**; không suy nó thành nguyên nhân đã xác nhận.

## Hệ quả cho đánh giá pipeline mới

Theo quyết định 2026-10-30: giữ primary "mọi p>.10" để so hồi quy và **thêm song song**
tiêu chí hiệu chuẩn placebo, khóa trước khi chạy:

- **KS-placebo:** tỉ lệ cửa sổ trượt redirect-vs-control ≤ control-vs-control lặp + 5 điểm %
  (cùng cohort, cùng index, cùng tap Attacker). Báo kèm CI bootstrap theo run.
- **KS-local:** 500 IPI ngay trước/sau completion cùng flow, p>.10. Báo cùng các control placebo
  ở cùng offset.
- **Effect-D:** median D(redirect, control) − median D(control lặp, control), kèm CI.
- **Frontend sensitivity:** cùng ba chỉ số trên ở tap frontend, nơi nền dừng; đây là nơi duy nhất
  thấy được dấu vết redirect.

Không chọn official chỉ vì đạt tiêu chí phụ; không đổi primary.

**Đã chấm trên 18 lượt H2 (6 cặp, `scripts/score_ks_placebo_20261030.py` →
[placebo_criteria.json](../../results/trial/exp1_tls/ks_root_cause_20261030/placebo_criteria.json)):**
primary 0/6 cả hai tap; KS-placebo đạt 4/6 (Attacker) và 5/6 (frontend); KS-local 6/6 và 5/6; effect-D
−0.024…+0.012. Monitor cùng-flow có hiệu chỉnh placebo nhạy tới jitter 5 µs mà không cờ redirect thật ở
Attacker (0/6): [P6b](../../results/trial/exp1_tls/stealth_monitor_20261030/README.md).
