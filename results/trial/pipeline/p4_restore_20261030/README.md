# P4 — clone bằng restore snapshot (pilot) — 2026-10-30

Nhóm **đổi pipeline / nhánh kiến trúc riêng** (phương án (c) "suspended machine" bài có cân nhắc,
không phải coldboot (b) bài chọn). Code: `lab/clone_manager.py` flag `RCD_CLONE_RESTORE=<dir>` (chỉ
clone, không áp victim; từ chối 409 nếu kèm ISO honeydata). `lab/build_restore_state.py` boot một
clone qua chính `boot()` (2048 MiB/1 vCPU, image Exp2 không LLM), chờ 10 s, live-migrate RAM ra
`state.bin`, giữ overlay làm `disk.qcow2`. State ở `lab/images/restore/` (git-ignored, ~290 MB).

## Lý do (rút từ đâu)

Blocking official RTTmax ~3.93 s; async 2026-10-26 latency phẳng nhưng cut 122–128; quiet/direct
chỉ −24–34% readiness, sàn coldboot ~3 s. Readiness <1 s là điều kiện để async cut gần 101.

## Pilot (N=3 mỗi arm, xen kẽ; `lab/pilot_pipeline_guards.py --parts p4`)

- `pilot/` (state `exp2-v1`): restore **0/3** (504). Nguyên nhân đã xác nhận qua QMP: builder gọi
  `stop` trước `migrate`, runstate paused đi theo stream nên clone tiếp tục ở trạng thái paused.
- `pilot_v2/` (state `exp2-v2`, live migrate, không stop):

| Arm | Readiness (s) | RSS lúc ready (MiB) | Dịch vụ | Lệch đồng hồ guest (s) |
|---|---|---|---|---|
| Coldboot | 4.245 / 4.255 / 3.287 | 332.2 / 333.0 / 314.8 | active | −1.04 / −0.96 / −0.86 |
| Restore | **0.248 / 0.253 / 0.224** | 327.1 / 326.9 / 327.0 | active | **−11.0 / −14.0 / −29.8** |

Restore nhanh ~17× nhưng **đồng hồ guest lùi đúng bằng tuổi snapshot**: lộ dấu (attacker chạy `date`,
log, TLS/cert time). Mọi clone restore còn dùng chung mgmt MAC/IP (10.99.0.99), nên chỉ 1 clone một
lúc; machine-id giống nhau ở cả hai arm (cùng golden), không phải rủi ro riêng P4.

## Sửa đồng hồ sau restore (pilot, N=3/arm, cùng image mỗi arm)

Image trial `victim-no-honeydata-rtcsync[-v2].qcow2` (`lab/vm/build_exp2_rtcsync.sh`, ngoài bài): service
root `rcd-rtcsync` step đồng hồ từ RTC (RTC giả lập theo giờ host) khi lệch > 2 s. Manager ở chế độ restore
chỉ báo ready khi đồng hồ guest lệch < 1 s (`clock_sync_s`, kiểm qua mgmt SSH).

| Pilot | Restore ready (s) | Chờ sync (s) | Lệch lúc ready (s) | Coldboot ready (s) |
|---|---|---|---|---|
| `pilot_rtcsync/` v1, chưa gating | 0.40 / 0.23 / 0.26 | — | **−34 / −41 / −67** (sau 3 s: −0.04) | 4.24 / 4.22 / 4.25 |
| `pilot_rtcsync_gated/` v1 | 2.01 / 2.27 / 2.25 | 1.76 / 2.02 / 2.03 | −0.07 / −0.06 / −0.05 | 4.24 / 4.25 / 4.21 |
| `pilot_rtcsync_v2/` (sysfs phát hiện, 0.2 s) | **1.36 / 1.18 / 1.23** | 0.99 / 0.94 / 1.00 | −0.16 / −0.16 / −0.15 | 4.21 / 4.27 / 4.24 |

v1 đọc RTC bằng `hwclock --get` (~1 s mỗi lần); v2 đọc `/sys/class/rtc/rtc0/since_epoch`.

## Exp2 full (3 lặp/arm, đảo thứ tự, image rtcsync-v2, 2048 MiB/1 vCPU, không LLM)

`PYTHONPATH=. $PY scripts/run_p4_restore_exp2_20261030.py`; chấm `rcd.netexp.analyze_exp2 --root <arm>`.

| Arm | Cut tại gói | RTTmax (ms) | Readiness (s) | Gói clone phục vụ | RSS peak (MiB) |
|---|---|---|---|---|---|
| `blocking_ack_cold` | 101 / 101 / 101 | 3296 / 4276 / 4260 | 3.29 / 4.26 / 4.24 | 25 | 334.9 / 334.1 / 332.8 |
| `async_cold` | **125** (không kịp chuyển) | 160 / 167 / 162 | 4.28 / 4.26 / 4.24 | **0** | 333.1 / 328.5 / 316.4 |
| `async_restore` | **107 / 106 / 111** | **158 / 159 / 160** | 1.03 / 0.81 / 1.62 | 19 / 20 / 15 | 324.6 / 315.3 / 324.5 |

**Thêm N (đợt 2, 30/10, `scripts/run_exp2_ext_ts_20261030.py`, cùng image/snapshot/config, xoay thứ tự):**
reps 4–8 cho blocking_ack_cold và async_restore → N=8; arm TSval xem [P4c](../p4_identity_20261030/README.md).

| N=8 | Readiness TB±SD (s) | Cut tại gói | RTTmax TB (ms) | RSS peak TB (MiB) |
|---|---|---|---|---|
| blocking_ack_cold | 4.132±0.343 | 101 ×8 | 4159 (3296–4310) | 334.4 |
| async_restore | **1.038±0.328** | 104–111 (TB 107.2) | **158.7** (158–161) | 319.0 |

Mọi 16 lượt: không mất gói/RST/retrans. Kết luận N=3 giữ nguyên ở N=8.

Mọi lượt: không mất gói, không RST, 0 server retrans, IP/MAC/TTL giữ. Async + restore là tổ hợp duy nhất
vừa giữ latency phẳng (gần Fig. 5) vừa chuyển sang decoy gần gói 101. Async coldboot không chuyển được
trong 125 gói, tức toàn bộ phiên tấn công sau alert do victim thật phục vụ.

**Tradeoff phải công bố:** (1) 5–10 gói sau alert vẫn do victim thật xử lý; (2) mọi clone tiếp tục từ cùng
một state RAM/disk (cùng mgmt MAC/IP 10.99.0.99, nên chỉ một clone một lúc; entropy pool/state tiến trình
giống nhau); (3) không gắn được ISO honeydata khi restore (409), nên chưa kết hợp với honeydata C/I; (4) đây
là phương án (c) suspended machine, không phải coldboot (b) của bài; không trộn KPI#2. N=3, một host.

## Chưa làm

Restore + honeydata (hot-plug sau resume, rồi attest), mgmt IP riêng cho từng clone, và đo hiệu ứng TCP
timestamp/uptime mà attacker có thể thấy sau resume.

## Restore + honeydata cho clone C/I (pilot, gate bật)

Image `victim-golden-restore.qcow2` (`RTCSYNC_SOURCE=golden lab/vm/build_exp2_rtcsync.sh`): golden có
honeydata + rtcsync v2 + `rcd-hdwatch` (đĩa nhãn `HONEYDATA2` xuất hiện thì thay `/srv/corp`). Snapshot
`golden-wiped-v1` dựng bằng `build_restore_state.py --wipe`: boot với ISO wipe, nên lúc lưu `/srv/corp`
có 0 file; state không chứa dữ liệu thật. Clone restore dựng lại đúng drive của nguồn, ready khi đồng hồ
đúng; manager hot-plug ISO honeydata đã approve qua QMP, rồi attest (retry ≤10 s).
`docker exec -e PYTHONPATH=/work rcd-lab python3 /work/lab/pilot_pipeline_guards.py --parts p4hd --out …`

| Arm (pillar C) | Đầu-cuối (s) | Ready / sync / attest (s) | File trong guest |
|---|---|---|---|
| Coldboot + file approve ×3 | 4.49 / 4.46 / 4.48 | 4.26 / 4.24 / 4.26; attest 0.21–0.23 | 5 approve, 0 giá trị thật |
| Restore + hot-plug ×3 | **0.72 / 1.35 / 0.69** | 0.57 / 1.19 / 0.55; sync 0.21–0.95; attest 0.14–0.15 | 5 approve, 0 giá trị thật |
| Restore, không file | 1.22 | 1.07 | 0 |
| Restore, file chứa PII | **422 sau 0.035 s**, không spawn QEMU | — | — |

Đã gỡ giới hạn 409 cũ. Chưa chạy Exp2 full với LLM honeydata thật (Exp2 không LLM).
