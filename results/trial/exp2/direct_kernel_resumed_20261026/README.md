# Exp2 direct Linux boot — full paired chạy lại

Thiết kế khóa trước đo: ba cặp xen kẽ control/treatment, thứ tự CT/TC/CT,
125 request, alert100/cut101, blocking, KVM cold boot qcow2 CoW, 2048 MiB/1 vCPU,
cùng image `victim-no-honeydata.qcow2`, cùng rootfs và probe hai dịch vụ.

**Kỹ thuật ngoài bài:** treatment dùng QEMU `-kernel/-initrd/-append` với chính
kernel/initramfs trích từ image control; bỏ boot từ disk/GRUB, giữ console và
guest services. Không dùng prewarm/snapshot, không đổi golden image. Đây là
full Exp2, tách khỏi năm cặp boot-only và lô full trước; [thiết kế gốc](../direct_kernel_20261026/README.md).

Kiểm trước: SHA image/kernel/initrd trùng lô gốc, notebook/scorer chạy remote;
watcher local được pause trong phép đo. Khóa sleep bằng `systemd-inhibit` chỉ
trong preflight/lô, không đổi NTP/clocksource. Chi tiết gián đoạn ngoài kỹ thuật
của lô trước ở [hồ sơ vận hành](../../../../docs/operation/incidents.md).

```bash
PY=/home/odixe/Tools/miniconda3/envs/rcd/bin/python
systemd-inhibit --what=sleep --mode=block --why='RCD paired Exp2 measurements' \
  env PYTHONPATH=. "$PY" scripts/isolated_trial.py \
  --out results/trial/exp2/direct_kernel_resumed_20261026/session -- \
  "$PY" scripts/run_direct_boot_full_trial_20261026.py \
  --out results/trial/exp2/direct_kernel_resumed_20261026/full
```

Tiêu chí trước chọn: conditions hợp lệ, đủ cả sáu run và 125 reply/run,
no loss/RST/retrans/IP/MAC/TTL/header change, alert100/cut101; báo readiness
TB±SD, từng paired delta, RTT pause, RSS và footprint kernel/initrd bổ sung.
Không gộp lô trước hoặc chỉ chọn treatment đẹp. Mọi lỗi giữ trial.

## Kết quả full

Conditions hợp lệ; ba cặp đủ125reply, alert100/cut101/noRST và giữIP/MAC/TTL/header.
Readiness control4.236±0.025s → direct3.553±0.602s (−16.12%); từng paired delta
−1.021/−1.028/0.000s, không bỏ cặp cuối. RSSpeak333.47→362.03MiB, kernel/initrd
ngoàiimage thêm khoảng28MiB. RTTmax trung bình4272.21→3598.89ms: blockingvẫn cópause.

**Giữtrial, chưa thayofficial.** PCAPmỗi run có4serverpayloadretrans cùngseq/ACK,
32bytegiống nhau; delta~0.37/0.75/1.49/2.93s, có cảcontrol vàtreatment. Không
đổlỗi directboot, không gọi noRST/noappLoss là noTCPRetrans. `retrans_audit.json`
giữ chỉsố/seq, `comparison.json` và paired_deltas.csv chứa sốtổng hợp. Cần kiểm
ACKbuffer lúcclone trước chọn phươngán mạnh hơn; RSS tăng và mộtcặp khôngnhanhhơn.
