# P4c — định danh riêng cho clone restore + TCP timestamp sau resume — 2026-10-30

Nhóm **đổi pipeline** (mở rộng [P4](../p4_restore_20261030/README.md)). Hai việc còn mở của P4: (1) mọi clone
restore dùng chung mgmt MAC/IP 10.99.0.99 của snapshot nên chỉ chạy được một clone một lúc, cùng chung state RNG;
(2) chưa đo dấu vết TCP timestamp/uptime mà attacker thấy sau resume.

## Thiết kế (rút từ đâu)

- Trạng thái virtio-net (MAC) nằm trong stream migration, nên không đổi được MAC từ dòng lệnh QEMU khi restore.
  Cơ chế hot-plug đĩa đã chạy được cho honeydata (P4 + `rcd-hdwatch`), nên dùng lại: manager tạo ISO nhãn
  `RCDID` (`mgmt`: MAC/IP theo port clone, `seed`: 64 byte ngẫu nhiên host), hot-plug qua QMP ngay khi
  `query-status` = running, **trước** probe readiness; probe chỉ hỏi IP mới.
- Guest `rcd-idwatch` (image `victim-golden-restore-id.qcow2`, `RCD_IDWATCH=1 RTCSYNC_SOURCE=golden
  lab/vm/build_exp2_rtcsync.sh`): đổi MAC/IP NIC mgmt, ghi seed vào `/dev/urandom` rồi ép reseed CRNG
  (ioctl `RNDRESEEDCRNG`). Ghi 16 byte urandom trước/sau reseed vào `/run/rcd-idwatch.log` cho phép đo.
- Manager: `RCD_RESTORE_IDENTITY=1` (mặc định tắt); snapshot `golden-wiped-id-v1` (`build_restore_state.py --wipe`,
  `/srv/corp` 0 file lúc lưu).

## Pilot: 3 clone restore đồng thời × 3 lặp

`docker exec -e PYTHONPATH=/work rcd-lab python3 /work/lab/pilot_pipeline_guards.py --parts p4id --out …`;
admission full (budget 3), gate P2, policy P3, pillar C, 5 file approve, op_id riêng mỗi request. Raw: [pilot.json](pilot.json).

| Chỉ tiêu | Kết quả |
|---|---|
| Request thành công | **9/9** (3 lặp × 3 đồng thời), wall 1.67–1.83 s cho cả 3 |
| Readiness mỗi clone | 1.29–1.63 s (đồng bộ đồng hồ 0.71–0.95 s, attest 0.15–0.18 s) |
| mgmt IP/MAC | đúng `10.99.0.<port>` / `52:54:00:99:00:<port>`, 9/9 |
| Clone SSH tới clone khác | 0/18 (P3 isolation) |
| `/srv/corp` | 5 file approve, 0 giá trị thật, 9/9 |
| 16 byte urandom **trước** reseed | **chỉ 3 giá trị khác nhau trên 9 clone** (6f49… ×4, 218b… ×4, 2bc3… ×1), lặp lại giữa các lượt |
| 16 byte urandom sau reseed | 9/9 khác nhau |
| `boot_id` | giống nhau ở cả 9 clone |
| uptime lúc hỏi | 17–26 s |

**Phát hiện bảo mật:** clone restore từ cùng snapshot **tái phát cùng chuỗi CRNG** cho tới lần reseed định kỳ
(kernel 6.1 reseed sau ~60 s). Mọi khóa/nonce sinh ngay sau resume (khóa phiên SSH, TLS, cookie) có thể trùng giữa
các clone; một attacker gặp hai clone có thể nhận ra. Reseed khi resume là bắt buộc nếu dùng P4.

**Dấu vết còn lại (chưa sửa):** `boot_id` chung giữa các clone (attacker phải gặp ≥2 clone mới thấy);
`ip link` hiện `permaddr 52:54:00:99:00:63` (MAC gốc của snapshot) ở NIC mgmt — NIC này không nằm trên data plane,
nhưng attacker có shell thấy được; uptime chỉ vài chục giây (coldboot cũng vậy, victim thì dài).

## TCP timestamp mà attacker thấy qua lúc cắt

`PYTHONPATH=. $PY scripts/audit_tcp_timestamps_20261030.py` → [tcp_timestamps.json](tcp_timestamps.json); dữ liệu
a1.pcap của [p4_restore_exp2](../p4_restore_exp2_20261030/README.md) và control của [p1_opid](../p1_opid_exp2_20261030/README.md).

| Arm | TSval lùi | Tốc độ TS trước/sau (Hz) | Bước TSval tại cắt so với xu hướng thời gian thực | Khoảng dừng |
|---|---|---|---|---|
| blocking_ack coldboot (6 lượt) | 0 | 1000 / 999.9–1000.3 | **−3296 … −4575 ms** | 3.30–4.58 s |
| async + restore (3 lượt) | 0 | 1000 / 999.9–1000.9 | **−49 … −111 ms** | 0.16 s |
| async coldboot (3 lượt) | 0 | — (không chuyển trong phiên) | — | — |

Controller dịch TSval của clone (`dts`) nên không lộ uptime clone và không có TSval lùi. Nhưng `dts` được tính để
TSval nối liền giá trị cuối của victim, nên **đồng hồ TS đứng yên suốt khoảng dừng**: so với thời gian thực,
TSval bị hụt đúng bằng thời gian chờ clone. Blocking hụt 3.3–4.6 s, attacker đo TSval theo thời gian thấy được.
Restore async hụt 0.05–0.11 s, nhỏ hơn RTT 150 ms.

### Sửa: `ts_wallclock` ở controller (đã thử)

Flag config `ts_wallclock: true` (mặc định tắt; `tcpstate.TS_WALLCLOCK`): `dts` cộng thời gian từ gói server cuối
của victim tới lúc nhận SYN/ACK của clone (Linux TS clock 1 kHz). Config `exp2_blocking_ack_ts.yaml`, `exp2_ts.yaml`.

| Arm (N=3) | Bước TSval tại cắt | Ghi chú |
|---|---|---|
| blocking_ack_ts (v1) | **−2.8 / −5.3 / −3.9 ms** | trước: −3.3…−4.6 s |
| async_restore_ts (v1) | +94 / +108 / +85 ms | **vượt**: SYN/ACK đến từ bắt tay lúc alert, đồng hồ backend đã chạy một phần khoảng dừng; v1 lấy `now` nên tính trùng |
| async_restore_ts2 (v2) | **−0.0 / +1.2 / −1.0 ms** | v2 lấy thời điểm nhận SYN/ACK (`PreHandshake.synack_t`) |

Mọi lượt: không TSval lùi, tốc độ 1 kHz, cut/readiness/RTT như arm không sửa (bảng ở
[p4_restore_exp2](../p4_restore_exp2_20261030/)). Image controller: `rcd/controller:dev` sau sửa v2; bản v1 tag
`rcd/controller:ts1-20261030`, bản trước TS tag `rcd/controller:opid-20261030`.
