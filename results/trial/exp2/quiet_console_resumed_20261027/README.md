# Exp2: direct kernel + quiet console, full paired mới

## Căn cứ trước chạy

[Screen cùng image/kernel](../quiet_console_20261027/README.md) đạt4/5 cặp,
median readiness giảm23.99%; gate đã khóa là4/5 và>=10%. Lô full trước bị dừng
theo yêu cầu user, giữ nguyên cả completed và partial; không ghép các cặp qua reboot.
Không coi dừng vận hành là thất bại kỹ thuật. Root này chạy lại đủ3 cặp mới,
không cộng N cũ hoặc chọn riêng lượt nhanh.

## Kỹ thuật ngoài bài và phép so

Control: BIOS boot + ACK splitting đã chọn. Treatment: cùng ACK splitting, boot
thẳng kernel/initrd trích từ guest và giảm console verbosity: bỏ earlyprintk,
thêm quiet/loglevel=3/systemd.show_status=0/rd.systemd.show_status=0. QEMU nạp kernel/initrd trực tiếp thay đường bootloader trên đĩa, giảm
serial output trên critical path; không khẳng định bỏ mọi firmware x86; chưa đo VM exits,
không quy riêng tác động từng flag. Không tắt service/console devices, không
prewarm hoặc restore snapshot. Guest coldboot mới, qcow2 CoW mới; host pagecache
có thể ấm. Giữ rootfs/noLLM/2048MiB/1vCPU/KVM/probe echo+SSH/125 requests/150ms.

Ba cặp xen kẽ; rep2 đảo thứ tự. Hash predecessor phải khớp trước chạy, lưu image
IDs/source riêng. Runner từ chối mọi run directory đã tồn tại, giữ partial.
Đo readiness, RTT pause, RSS/overlay, đủ125 replies, alert100/cut101,
loss/RST/retrans, IP/MAC/TTL/header. Không đổi ngưỡng để khớp Fig.5.
Probe hiện sleep50ms; bước readiness~1s chưa giải thích chắc, ARP chỉ là giả thuyết.
Không nhận giống hoàn toàn phần cứng/image paper; không claim payload hết blocking.

```bash
PYTHONPATH=. /home/odixe/Tools/miniconda3/envs/rcd/bin/python scripts/isolated_trial.py --profile-processes --out results/trial/exp2/quiet_console_resumed_20261027/session -- /home/odixe/Tools/miniconda3/envs/rcd/bin/python scripts/run_quiet_resumed_20261027.py
```

## Trạng thái và bài học

Đủ6meta, clockOK/0steps, CPUhostTB8.82%; mọi6run125reply/alert100/cut101,
no loss/RST/serverretrans, IP/MAC/TTL/header đạt. [comparison](comparison.json),
[raw/source hashes](raw_manifest.json), [điều kiện](session/conditions.json),
[control rounds](full/control/rounds.csv), [quiet rounds](full/quiet/rounds.csv).

| Chỉ số TB±SD, N3 mỗi arm | BIOS+ACK | Direct+quiet+ACK |
|---|---:|---:|
| Readiness (s) | 4.247±0.012 | 3.196±0.014 |
| Max RTT (ms) | 4262.476±11.501 | 3210.243±13.050 |
| QEMU peak RSS (MiB) | 326.067±9.187 | 360.467±2.274 |
| Overlay (MiB) | 3.147±0.075 | 2.917±0.156 |
| Chức năng/stealth | 3/3 | 3/3 |

Cả3 cặp nhanh hơn: readiness−1.073/−1.033/−1.047s, mean−24.75%.
RSS+42.9/+26.6/+33.7MiB, mean+10.55%. Không cộng lô screen/full cũ vàoN.
**Giữtrial:** startup và blockingpause tốt hơn nhưng RSS tăng; chưa chọn một
phương án thay official làm mọi chi phí tốt hơn. Cảhai readiness đã dưới mốc
~4.8s Fig.5; vẫn chưa tái lập đường attackerRTT phẳng của hình, payload blocking.

Bài học: directboot+quiet giảm đường khởi động nhưng cần báo RAM đánh đổi.
Chưa tách nguyên nhân RAM: bộnạp directkernel/initrd, touchedguestpages và qemu
allocation đều là ứng viên; không gọi overhead34MiB toànhost khi mới đoQEMU.
Bước tiếp nếu tối ưuRAM: đo smaps/guestmemory và tách độ lớn initramfs với cùng
services, trước khi thử giảm image. Không giảm VM2048MiB hoặc tắt dịch vụ để
làm đẹp cost. Boot-only đủ gate không thay bằng chứng PCAP full.

