# Exp2: direct Linux boot, cùng image/rootfs

Trial boot-only5cặp xen kẽ, đang kiểm full3cặp, chưa chọn official. Kỹ thuật ngoài bài: QEMU nạp
vmlinuz/initrd lấy read-only từ chính image Exp2 đang chọn, bỏ bước boot từ disk/GRUB;
root=PARTUUID cũ, giữ console/earlyprintk, không sửa filesystem/guestservices.
Giữ KVM coldboot, qcow2CoW,2048MiB/1vCPU, hai NIC và hai probe11111/22.
Không dùng suspendedsnapshot/prewarm. Kernel/initrd ngoài qcow2 thêm chi phí
lưu trữ; hash tại extract.log, file ignored dưới lab/images/exp2-direct-boot/.

Giả thuyết: overhead firmware/bootloader góp phần readiness, bỏ bước đó có
thể giảm thời gian mà không đổi định nghĩa sẵn sàng. So với optimized image
mask/repack, không so lại golden gốc hoặc số WSL để quy hiệu quả.

```bash
docker exec rcd-lab bash /work/lab/vm/extract_direct_boot.sh
PYTHONPATH=. python scripts/isolated_trial.py --out results/trial/exp2/direct_kernel_20261026/session -- python scripts/run_direct_boot_trial_20261026.py
```

Extraction từ chối overwrite, cần không VM đang chạy. Boot-only không có
attacker/IDS/handover, không dùng thay fullExp2. Nếu hiệu quả ổn định, tiếp
pairedfull blocking125packet; phải kiểm loss/RST/cut/readiness/storage/RSS.
Mọi lần lỗi giữ riêng, không chỉ chọn bootnhanh. Console không quiet trong
nhánh này để tách hiệu quả bootpath khỏi hiệu quả giảm logging.

Directboot dùng -kernel/-initrd/-append, không khẳng định bỏ mọi firmware x86. [QEMU docs](https://www.qemu.org/docs/master/system/linuxboot.html).

## Kết quả / quyết định khi dừng

Boot-only5cặp, clock_ok=true: control4.0274±0.4536s,
direct3.1886±0.0186s, giảm20.83%; cả5paired delta âm, không lọc controlr4
nhanh3.218s. Dữ liệu tại boot_summary.json và boot_only/.

Full3cặp blocking125packet đã kết thúc: treatment readiness3.2167±0.0157s,
alert100/cut101, đủ125reply/noRST/loss. **Toàn lô không đủ điều kiện promote:**
full_session/conditions.json clock_ok=false, realtime−monotonic nhảy4181.069s.
Journal xác nhận host suspend14:05:52→15:15:37; controlr2 RTTmax4,184,746ms.
Đây là suspend thật, không phải quay lại lỗi NTP/WSL; không sửaclocksource/NTP.
Giữ mọi6lượt/CSV, không dùng nhóm không bị ngủ để ghép chọn riêng kết quả.
Số full chỉ mô tả raw, không dùng làm hiệu quả paired đã xác nhận.

**Giữtrial, official cũ giữ nguyên.** Muốn chọn phải rerun fullpaired trong
phiên không suspend (có thể dùng systemd-inhibit theo quyền phù hợp).
Kernel/initramfs ngoàiimage tăng footprint, không đổi guestkernel/rootfs.
Bài học: kiểm monitor và journal trước nhận số; boot-only nhanh không thay full.
