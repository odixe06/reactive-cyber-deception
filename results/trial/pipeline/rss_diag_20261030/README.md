# Chẩn đoán RSS +10.55% của direct kernel + quiet (Exp2 coldboot) — 2026-10-30

Câu hỏi mở từ [quiet_console_resumed](../../exp2/quiet_console_resumed_20261027/README.md): direct+quiet giảm
readiness 24.75% nhưng QEMU peak RSS +10.55% (+26.6…+42.9 MiB); nguyên nhân chưa tách (bộ nạp kernel/initrd,
trang guest bị chạm, cấp phát QEMU). Đo chẩn đoán, không phải pipeline mới.

## Cách đo

`docker exec -e PYTHONPATH=/work rcd-lab python3 /work/lab/pilot_pipeline_guards.py --parts rss --out /work/results/trial/pipeline/rss_diag_20261030`

Image `victim-no-honeydata.qcow2`, 2048 MiB/1 vCPU, clone qua `clone_manager.boot()`; 3 arm × 3 lặp, xoay thứ tự:
`bios` (bootloader trên đĩa), `direct` (kernel/initrd `lab/images/exp2-direct-boot`, cmdline gốc), `direct_quiet`
(cùng kernel/initrd, cmdline quiet của trial cũ). Lúc ready và sau 10 s: tách `/proc/<qemu>/smaps` thành vùng
RAM guest (mapping anon 2048 MiB), anon khác (heap, bản sao QEMU) và file-backed; trong guest đọc `/proc/meminfo`.
Raw: [pilot.json](pilot.json), log manager `rss_*_manager.log`.

## Kết quả (MiB, lúc ready)

| Arm | Readiness (s) | RSS tổng | RAM guest | Anon khác | File-backed | Guest MemFree |
|---|---|---|---|---|---|---|
| bios | 4.31 / 3.23 / 4.21 | 334.9 / 322.5 / 334.7 | 302 / 290 / 302 | 20.5–20.6 | 12.0–12.2 | 1811.2–1811.7 |
| direct | 3.19 / 3.21 / 3.19 | 364.2 / 358.1 / 364.2 | 304 / 298 / 304 | 34.0–34.3 | 25.9–26.0 | 1811.4–1811.8 |
| direct_quiet | 3.21 / 3.17 / 3.17 | 361.8 / 363.7 / 362.0 | 302 / 304 / 302 | 33.8–34.0 | 25.8–26.1 | 1811.5–1811.9 |

Mapping lớn nhất thêm vào ở cả hai arm direct: `initrd.img` file-backed **13.9 MiB** (= kích thước file) và một
mapping anon **13.5 MiB** (= `vmlinuz` 14.17 MB, bản sao kernel QEMU giữ cho fw_cfg). Sau 10 s không đổi.

## Kết luận

- Phần tăng ~27 MiB **nằm ở QEMU host, không ở guest**: RAM guest và meminfo guest như nhau giữa 3 arm.
  = bản sao kernel (anon, riêng từng clone) + initrd mmap (page cache, dùng chung giữa các clone cùng file).
- `quiet` không ảnh hưởng RSS; lợi ích readiness đến từ bỏ đường bootloader, không từ console.
- Mức +42.9 MiB ở cohort cũ là do arm BIOS dao động (RAM guest 290–302 MiB, đỉnh khác nhau), không phải direct.
- Chi phí cố định theo kích thước kernel/initrd, không tăng theo thời gian. Với N clone đồng thời, phần riêng
  từng clone ~13.5 MiB; initrd chia sẻ. Hệ quả: báo cost direct boot = +~27 MiB RSS/clone (≈ +8%), giảm được
  bằng initrd nhỏ hơn (`dracut --hostonly`/bỏ module) nếu cần; chưa thử vì không đổi dịch vụ guest.
