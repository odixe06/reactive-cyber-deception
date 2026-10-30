# P4 + honeydata LLM thật (Gemini), Exp2 full — và P4d pool — 2026-10-30

Nhóm **đổi pipeline**. Việc còn mở của P4: chưa chạy Exp2 với honeydata LLM thật qua restore. User chốt provider
Gemini flash-lite (2026-10-30). Exp2 của bài không dùng LLM; đây là kịch bản C/I (pillar C, honeydata bật) để đo
đường deploy đầy đủ: LLM → gate P2 → ISO/hot-plug → attest → handover.

## Cấu hình chung

`exp2_honeydata.yaml` (async, pillar C), 125 gói, 2048 MiB/1 vCPU, image `victim-golden-restore-id.qcow2` cho
victim và clone; P1 full + P2 gate + P3 policy. Service honeydata `HONEYDATA_METHOD=combo` (trial: field JSON
hybrid sentence-style → canonical entity → P5 format repair; image `rcd/honeydata:dev` build lại, bản cũ tag
`rcd/honeydata:pre-combo-20261030`). Smoke trước khi chạy: Gemini combo 2.65 s, gate approve 5/5; phương pháp
gốc của bài (viết lại toàn văn) 2.31 s, gate cũng approve 5/5 ở mẫu đó (1 lượt).

| Arm | Lệnh | Clone |
|---|---|---|
| cold_hd | `scripts/run_p4_honeydata_exp2_20261030.py` | coldboot, ISO honeydata lúc boot |
| restore_hd | (cùng script, xoay thứ tự) | restore `golden-wiped-id-v1` + identity (P4c) + hot-plug honeydata |
| restore_pool (P4d) | `scripts/run_p4_pool_exp2_20261030.py` | như restore_hd, honeydata lấy từ pool sinh trước |

## Kết quả (N=3/arm)

| Arm | Readiness (s) | LLM (s) | Cut tại gói | RTTmax (ms) | hd_leak | FC / SS | Mất gói / RST / retrans |
|---|---|---|---|---|---|---|---|
| cold_hd | — | ~2.5 | **không chuyển ×3** | 154–158 | — | — | 0 / 0 / 0 |
| restore_hd | 3.51 / 3.90 / 3.46 | 2.50 / 2.44 / 2.61 | 125 / 125 / 124 | 154.8 / 154.1 / 158.1 | 0.0 | .98 / .67 | 0 / 0 / 0 |
| restore_pool | **1.53 / 1.55 / 1.89** | 0 | **112 / 112 / 114** | 154.8 / 155.2 / 154.0 | 0.0 | .98 / .67 | 0 / 0 / 0 |

- **cold_hd:** sau alert (gói 100) phiên chỉ còn 25 gói × 150 ms ≈ 3.75 s, còn LLM 2.5 s + coldboot 4.2 s ≈ 7 s.
  Client kết thúc, teardown của `exp2.py` (`pkill -f qemu-system`) giết clone đang boot; manager báo 502 "QEMU
  exited". Đã xác nhận bằng một lượt debug (`debug_cold/`, thêm PID/trạng thái vào lỗi fail-fast: PID clone là
  zombie, tức QEMU thật bị giết). Toàn bộ phiên sau alert do victim thật phục vụ.
- **restore_hd:** LLM chiếm ~70% readiness; cut ở gói 124–125, tức clone hầu như không phục vụ gói nào trong phiên.
- **restore_pool (P4d):** bỏ LLM khỏi đường găng, readiness = restore + identity + đồng bộ đồng hồ + hot-plug
  + attest; cut 112–114, latency phẳng. Không giá trị thật nào trong clone (hd_leak 0, hd_identical 0).

## P4d — honeydata pool: lý do và thiết kế

Rút ra từ restore_hd: readiness 3.5–3.9 s, trong đó LLM 2.4–2.6 s; honeydata chỉ phụ thuộc asset (tài liệu nhạy cảm
của victim), không phụ thuộc cuộc tấn công, nên sinh được trước alert. Manager: `RCD_HONEYDATA_POOL=<dir>` (mặc định
tắt); mỗi clone C/I lấy một bộ `<dir>/<set>/` (đổi tên `used-*`, dùng một lần), hết pool thì gọi LLM như cũ; gate P2
vẫn approve lúc dựng ISO. Trial này nạp mỗi lượt một bộ = file Gemini combo mà restore_hd lượt cùng số đã cắm
(không gọi API thêm). **Tradeoff:** bộ honeydata tồn tại trên host trước khi dùng (cần bảo vệ như artefact đã
approve); cần nạp lại pool sau mỗi lần dùng; nội dung không thay theo thời điểm tấn công.

## Giới hạn

N=3, một host; FC/SS trên 5 tài liệu victim1 (không phải đánh giá Exp3). Lượt pool dùng lại đúng các bộ của
restore_hd nên FC/SS trùng. Cold_hd ở chế độ blocking sẽ chuyển được nhưng giữ flow ≥7 s (chưa chạy).
