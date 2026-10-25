# TLS: pacing TCP public bằng fq

**Trial; chưa chọn chính thức.** Cùng TCP proxy + OVS forwarding, 16 H2 stream,
TBF/netem hai chiều như `dataplane_proxy16_20261025`, thêm đúng qdisc `fq maxrate
52mbit` tại egress public của frontend. Lý do: TBF giới hạn throughput nhưng vẫn
cho microburst; thử pacing theo flow để giảm biến thiên IPI.

**Ngoài bài:** qdisc/pacing cụ thể không được công bố; TCP relay/private switch/
CRIU vẫn là extra mechanism. Không thêm jitter giả, không sửa timestamp/cắt gói,
không đổi metric/500 IPI/ngưỡng. Có matched control và repeat control.
`fq_qdisc.txt` chứng minh cấu hình thực sự được kernel chấp nhận.

```bash
PYTHONPATH=. python scripts/isolated_trial.py --out results/trial/exp1_tls/fq_pacing_20261026/session -- python scripts/run_tls_comparison_20261025.py --branches fq_pacing
```

## Kết quả / quyết định

1 redirect + 2 control: Th 48.245839 Mbit/s, ΔTh **−2.992566%**, ΔRTT +0.025988 ms,
retrans/RST 0, phiên tiếp tục. KS min **6.47848e-142**, median 1.45322e-50 trên
166 cửa sổ. Không chọn: trượt cả throughput và KS. Chi tiết `redirect/rounds.csv`;
clock 0 bước nhảy, CPU host TB 9.49% trong `session/conditions.json`.
