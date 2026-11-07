# Pilot D Exp1 mã hóa — 2026-11-06

**Trial.** Tiêu chí khóa trước khi chạy. Câu hỏi: sau handover, phiên đang mở có nhận nội dung honey thay dữ liệu thật mà không để lộ dấu hiệu không?

Cơ chế: file honey cùng kích thước bind-mount đè `blob.bin` trong mount namespace của honey lúc setup. Sau restore, nginx mở cùng đường dẫn nên đọc nội dung honey; handover không thêm bước.
Nội dung honey ở đây là byte ngẫu nhiên: pilot chỉ kiểm đường dữ liệu, không kiểm độ thật của nội dung (đó là phần Exp3). Chỉ H2; SSH làm tiếp nếu D đạt; MQTT không có đọc file, N/A.

Cấu hình: profile Exp1 + `scripts/lock_cpus.sh`, kiến trúc F, 16 stream, return shaping, `http2_max_requests 100000`. Workload `experiments/exp1_spe/h2_content_client.py` thay `h2load` ở cả ba nhánh để đọc được body.
Ba nhánh, N=2, xen kẽ theo rep: `redirect_nod` (F), `redirect_d` (F+D), `control`.

```bash
R=results/trial/exp1_spe/d_pilot_20261106; C=experiments/exp1_spe/trial/proxy_fast
A="--protos h2 --seconds 60 --h2-streams 16 --duplex-rate --h2-max-requests 100000 --script exp1_spe_content.py"
for rep in 1 2; do
  python -m experiments.exp1_spe.run $A --reps $rep --out $R/redirect_nod --config $C/controller.yaml
  python -m experiments.exp1_spe.run $A --reps $rep --out $R/redirect_d --config $C/controller.yaml --honey-blob
  python -m experiments.exp1_spe.run $A --reps $rep --out $R/control --config $C/control.yaml
done
python -m experiments.exp1_spe.content --root $R/redirect_d
python -m experiments.exp1_spe.wire --redirect $R/redirect_d --control $R/control
```

D đạt khi đủ cả năm, ở mọi rep:

1. CRIU ok, phiên sống, RST 0, không response lỗi, mọi response đúng kích thước.
2. `redirect_d`: 0 response thật cho request gửi sau handover.
3. `redirect_nod`: có response thật sau handover, chứng minh phép thử phát hiện được rò dữ liệu.
4. `migrate_s` của `redirect_d` không quá median `redirect_nod` + 10 ms.
5. `redirect_d` so với control: |ΔTh| ≤ 2%, |ΔRTT| ≤ 3 ms, retrans theo dải byte ≤ 0.2%, segment phổ biến bằng control.

Response đang truyền lúc handover có thể lẫn hai nguồn: đếm là `other`, báo riêng, không tính vào tiêu chí 2. Quy tắc loại run: p95 CPU host > 20%, đo lại.

## Kết quả

6/6 run đủ, khóa CPU giữ suốt, p95 CPU host ≤ 10.9%, alert đúng 100, 0 RST, 0 response lỗi, mọi response 262144 byte.

| Nhánh | Rep | Trước handover: thật / honey / lẫn | Request sau handover: thật / honey | migrate s | ΔTh % | ΔRTT ms | Retrans % | D |
|---|---|---|---|---:|---:|---:|---:|---:|
| không D | r1 | 467 / 0 / 0 | **888** / 0 | 0.085 | −0.00 | −0.38 | 0.023 | 0.082 |
| không D | r2 | 463 / 0 / 0 | **896** / 0 | 0.076 | −0.00 | −0.00 | 0.022 | 0.032 |
| D | r1 | 461 / 2 / 2 | **0** / 891 | 0.083 | −0.00 | −0.23 | 0.022 | 0.160 |
| D | r2 | 464 / 2 / 0 | **0** / 885 | 0.075 | −0.00 | +0.00 | 0.024 | 0.124 |

**D đạt cả 5 tiêu chí ở mọi rep.** Segment 1448 như control; control retrans 0.003%, 0.022%. Không thêm thời gian handover.

Giới hạn: N=2, chỉ H2, một file, nội dung là byte ngẫu nhiên. D không thu hồi dữ liệu thật đã gửi trước handover (~460 response). Response đang truyền có thể lẫn thật và honey (2 ở r1).

Cần theo dõi: D của nhánh có D cao hơn nhánh không D ở cả hai rep. Ngoài tiêu chí, KS N/A, N=2 chưa phân biệt được với nhiễu; kiểm ở N lớn, cùng null control.
