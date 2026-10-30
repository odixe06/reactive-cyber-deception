# Bàn giao — 2026-10-30 (Notion đợt 2 + backup v2)

Đợt 1 (KS root cause, P1–P6 lần đầu, Notion 30/10): [session-log](session-log.md), [Notion 30/10](notion-publication-20261030/README.md).
Đợt 2 theo yêu cầu user "thực hiện thử nghiệm với tất cả các đề xuất trên" (5 việc mở của bàn giao đợt 1). Provider
LLM cho Exp2 honeydata: Gemini flash-lite ([decisions](../decisions.md)).

## Trạng thái khi dừng (đã kiểm)

- Git: mọi thay đổi đã commit/push. 95 test `tests/` PASS.
- Docker: `rcd-lab` đang chạy, không VM/QEMU sống (chỉ zombie dưới PID 1), controller/ids/honeydata đã dừng.
  Không có campaign, analyzer, watcher hay kernel Kaggle nào chạy (đợt 2 không dùng Kaggle).
- Image Docker build lại (code mới đều sau flag mặc định tắt): `rcd/controller:dev` (op_id/retry + ts_wallclock v2;
  bản trước giữ tag `pre-opid-20261030`, `opid-20261030`, `ts1-20261030`), `rcd/honeydata:dev` (method combo;
  bản trước `pre-combo-20261030`).
- Artefact lớn ngoài Git (git-ignored, **đang backup Release v2**): thêm `lab/images/victim-golden-restore-id.qcow2`,
  `lab/images/restore/golden-wiped-id-v1`; pcap các cohort mới (`p6b_online` ~4.5 GB). Dựng lại image/snapshot bằng
  `RTCSYNC_SOURCE=golden RCD_IDWATCH=1 lab/vm/build_exp2_rtcsync.sh` + `build_restore_state.py --wipe`.
- Notion đợt 2 đã cập nhật: 5 page mới, sửa P1/P4/P6b và trang mẹ; [publication](notion-publication-20261030-round2/README.md).
- Theo yêu cầu user, đang tạo backup độc lập thứ hai: [restore v2](backup-20261030-v2/RESTORE.md).
  Workspace `/home/odixe/rcd-backup-20261030-v2/`; inventory credential-safe 4 worker đang chạy, runtime đã đóng gói; conda đã restore sang prefix mới,
  95/95 tests PASS và pip check PASS. Helper cũ dừng ở 2 symlink boot nội bộ; đã kiểm target,
  dùng scanner tạm `work/inventory_parallel.py` + `project-symlinks.json`, không sửa source helper.
  Kiểm log `work/inventory.log`, `work/project.log`, `work/upload-parts.log`,
  `work/verify-project.log`, `work/verify-runtime.log`; chỉ coi xong khi Release có `VERIFIED.json` verified.

## Kết quả đợt 2 (đầu mối)

| Việc | Kết quả | README |
|---|---|---|
| #4 RSS direct+quiet | +~27 MiB = bản sao kernel (anon) + initrd mmap trong QEMU; RAM guest như nhau; quiet không đổi RSS | [rss_diag](../../results/trial/pipeline/rss_diag_20261030/README.md) |
| #3 op_id | controller op_id + retry; manager gốc + retry → 500, không redirect 3/3; full → 1 QEMU, cut 101 3/3 | [p1_opid](../../results/trial/pipeline/p1_opid_exp2_20261030/README.md) |
| #2 P4 mgmt IP riêng | identity ISO + reseed: 3 clone restore đồng thời 9/9; CRNG tái phát trước reseed (3 giá trị/9 clone) | [p4_identity](../../results/trial/pipeline/p4_identity_20261030/README.md) |
| #2 TCP timestamp | TSval đứng yên trong khoảng dừng (blocking −3.3…−4.6 s); `ts_wallclock` v2 còn ±1–5 ms | như trên |
| #2 Exp2 + Gemini | restore_hd cut 124–125 (LLM 2.5 s chiếm ~70%); cold_hd không kịp chuyển; **P4d pool** cut 112–114 | [p4_honeydata](../../results/trial/pipeline/p4_honeydata_exp2_20261030/README.md) |
| #1 P6b online | cơ chế + rollback CRIU 0.16 s đạt; false alarm 2/3 → **không đạt**, không chọn | [p6b_online](../../results/trial/exp1_tls/p6b_online_20261030/README.md) |
| #5 thêm N | Exp2 N=8: async+restore 1.04±0.33 s, cut 104–111, RTTmax ~159 ms; blocking_ack 4.13 s, cut 101, RTTmax ~4.16 s | [P4](../../results/trial/pipeline/p4_restore_20261030/README.md) |

Official **không đổi**. Flag mới: `RCD_RESTORE_IDENTITY`, `RCD_HONEYDATA_POOL`, `HONEYDATA_METHOD=combo`,
controller `clone.op_id`, `clone.retry_timeouts_s`, `ts_wallclock`, lab `--stealth-monitor`/`--monitor-*`.

## Việc tay của user

Không bắt buộc. Nếu máy khởi động lại: `sudo systemctl start docker && docker compose up -d --no-build lab`.
User đã yêu cầu backup Release thứ hai; không cần xin phép lại. `.env`/credentials tài khoản thật tự giữ riêng.

## Chờ user quyết định / việc tiếp theo đề xuất (chưa chạy)

1. **Chọn official cải tiến?** Exp2 async+restore(+identity, ts_wallclock) có N=8 (không phải 100/cấu hình như
   quy ước); Exp3 P5 đã đủ 2×1000/model. Cần user chốt: giữ trial, hay mở campaign 100 lượt cho cấu hình chọn.
2. P4: còn lộ `boot_id` chung và `permaddr` NIC mgmt; pool honeydata cần cơ chế nạp lại và bảo vệ trên host.
3. Exp2 + LLM chế độ blocking (cold_hd chỉ chuyển được nếu giữ flow ≥7 s) nếu cần đối chứng với bài.
4. P6b: nếu tiếp tục thì hiệu chỉnh ngưỡng trong cùng phiên/flow; hiện không khuyến nghị.
5. Hoàn tất backup v2: archive project + quyền thư mục, upload, tải ngược kiểm SHA256 và từng file trong tar;
   cập nhật bằng chứng/Notion/commit bàn giao. Không chạy experiment trong lúc backup.
