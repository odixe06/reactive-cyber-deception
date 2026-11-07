# Pilot F Exp1 mã hóa — 2026-11-06

**Trial.** Tiêu chí khóa trước khi chạy. Câu hỏi: relay TCP cố định (F, kèm C và O) có tránh segment 524 byte của B1 trên H2,
không làm hỏng SSH/MQTT?

Cấu hình chung = Exp1: `experiments/exp1/compose.common.yaml` (controller CPU2/2GiB, lab CPU4–7/6GiB, IDS CPU4–7/1GiB),
orchestration CPU8–15, CPU2–7 và 9 GiB khóa riêng bằng `scripts/lock_cpus.sh`, WARNING30, cùng image manifest Exp1, cùng rule; guard chặn traffic khi sai. Cùng workload: H2 16 stream,
return shaping, `http2_max_requests 100000`, MQTT broker copy tương thích CRIU. N=2/giao thức/nhánh. B1 chạy cùng block
(`redirect_b1`, `control_b1`) để so cùng boot. F khác B1 duy nhất ở `lab/exp1_tls_proxy.py` +
`experiments/exp1_spe/trial/proxy_fast/{controller,control}.yaml`.

```bash
R=results/trial/exp1_spe/f_pilot_20261106; B=experiments/exp1_spe/baseline; C=experiments/exp1_spe/trial/proxy_fast
A="--protos ssh h2 mqtt --seconds 60 --h2-streams 16 --duplex-rate --mqtt-criu-compat --h2-max-requests 100000"
for rep in 1 2; do
  python -m experiments.exp1_spe.run $A --reps $rep --out $R/redirect_b1 --config $B/controller.yaml
  python -m experiments.exp1_spe.run $A --reps $rep --out $R/control_b1 --config $B/control.yaml
  python -m experiments.exp1_spe.run $A --reps $rep --out $R/redirect --config $C/controller.yaml --script exp1_tls_proxy.py
  python -m experiments.exp1_spe.run $A --reps $rep --out $R/control --config $C/control.yaml --script exp1_tls_proxy.py
done
python -m rcd.netexp.analyze_exp1_tls --root $R/redirect --ctrl $R/control
python -m experiments.exp1_spe.ks --redirect $R/redirect --control $R/control
python -m experiments.exp1_spe.wire --redirect $R/redirect --control $R/control
```

F đạt khi đủ cả bốn, ở mọi rep:

1. CRIU ok, phiên sống, RST 0, cả 3 giao thức.
2. H2: segment phổ biến nhất sau handover tại tap Attacker bằng control.
3. H2: |ΔTh| ≤ 2% so với control (ngưỡng bài báo).
4. SSH và MQTT: |ΔTh| ≤ 2%, |ΔRTT| ≤ 3 ms.

KS chỉ mô tả, chưa có verdict vì chưa có control-vs-control. Không đạt vẫn giữ raw và ghi kết quả.
Backend sau restore có thể vẫn 524 trên link private (`h2.pcap`); dùng để kiểm cơ chế, không phải tiêu chí.

Quy tắc loại run, đặt trước khi xem kết quả đo: p95 CPU host > 20% (`host_samples.csv`). Raw giữ ở `excluded_host_load/`.

## Kết quả

24/24 run đủ, khóa CPU giữ suốt, CRIU ok 12/12, alert đúng PSH/ACK thứ 100 ở 12/12 run redirect, 0 RST, 0 retrans.
5 run đầu vượt p95 20% được đo lại, raw ở `excluded_host_load/`. `client_exit` 124 ở SSH là `timeout` kết thúc luồng upload.

| Nhánh | Proto | ΔTh % r1, r2 | ΔRTT ms r1, r2 | Segment server sau handover | D r1, r2 |
|---|---|---|---|---|---|
| B1 | SSH | +0.04, −0.01 | +0.14, −0.48 | như control | 0.218, 0.196 |
| B1 | H2 | **−57.34, −49.61** | −50.60, −47.38 | **524** (control 1448) | 0.012, 0.124 |
| B1 | MQTT | −0.02, −0.04 | −2.16, +0.01 | như control | 0.258, 0.080 |
| F | SSH | +0.53, +0.22 | +0.04, −0.04 | như control | 0.160, 0.096 |
| F | H2 | −0.00, −0.00 | −0.00, +1.62 | 1448 như control | 0.084, 0.034 |
| F | MQTT | +0.01, −0.05 | +0.08, −0.03 | như control | 0.068, 0.106 |

**F đạt cả 4 tiêu chí ở mọi rep; B1 trượt tiêu chí H2.** N=2, gói F+C+O chưa tách đóng góp từng phần. KS N/A vì dưới 6 control/ô, D chỉ mô tả.

Trên chặng private của F, backend restore vẫn phát segment 524: relay che nó khỏi Attacker, không sửa nó.

B1 H2 r1 có D=0.012 dù Th −57%: KS trên IPI không thấy mất throughput này, nên không dùng KS một mình.

ACK của socket nhận bulk: MQTT redirect và control trùng nhau (1.87–1.94 gói/ACK), không lặp lại 1.01 của trial cũ. SSH B1 2.6–3.0 so với control 2.4–2.6, nhưng SSH của F dao động 2.0–4.0 giữa các run dù socket public không restore, nên N=2 chưa quy được cho CRIU. Độ trễ data→ACK lệch dưới 1 ms ở run đối chiếu được.

Retrans đếm theo dải byte (`wire.py`, 20 s từ handover): B1 H2 1.38%, 0.98%, vượt ngưỡng 0.2%; control 0.02–0.03%; F 0.03%, 0.02%. Analyzer cũ báo 0% vì so trùng đúng seq,
không thấy dữ liệu phát lại đã cắt thành segment khác. SSH, MQTT 0 ở cả hai nhánh.

