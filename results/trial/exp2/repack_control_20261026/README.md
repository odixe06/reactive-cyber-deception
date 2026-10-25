# Exp2: control đóng gói lại qcow2

Control bổ sung để tách ảnh hưởng disk layout/compression khỏi bỏ chờ honeydata.
Image tối ưu được sửa qua raw rồi đóng qcow2 lại, nên footprint tăng 351 MiB→~1.1 GiB;
so gốc/tối ưu không được diễn giải là chỉ có một biến vật lý thay đổi.

Tạo `victim-repacked-control.qcow2` bằng convert qcow2→qcow2 không compression,
**không sửa nội dung guest/không mask unit**; `qemu-img compare` kiểm dữ liệu guest
giống hệt golden gốc. Boot-only cùng 2048 MiB/1 vCPU và hai readiness port, 3 lượt.
Đây là control ngoài quy trình bài, không phải full Exp2, không đưa vào official.

```bash
docker exec rcd-lab qemu-img convert -f qcow2 -O qcow2 /work/lab/images/victim-golden.qcow2 /work/lab/images/victim-repacked-control.qcow2
docker exec rcd-lab qemu-img compare -f qcow2 -F qcow2 /work/lab/images/victim-golden.qcow2 /work/lab/images/victim-repacked-control.qcow2
docker exec rcd-lab python3 /work/lab/exp2_boot_bench.py --golden /work/lab/images/victim-repacked-control.qcow2 --reps 3 --out /work/results/trial/exp2/repack_control_20261026/isolated
```

## Kết quả

`image_compare.log`: Images are identical. Repack riêng 3 boot: 5.373/5.394/5.259 s.
Lô `paired_session/` tiếp theo xen kẽ thứ tự theo rep, cùng host/phiên và không job
nặng: repack+unit chờ **5.301/5.322/5.251 s**; cùng repack bỏ chờ
**3.267/3.251/4.226 s**. TB ± SD: 5.291±0.036 → 3.581±0.558 s, giảm 32.3%.
Clock toàn lô 0 bước nhảy, CPU host TB 8.05%. Không đưa boot-only vào full Exp2.

Repack cũng ảnh hưởng startup, nên mức giảm 33.8% ở 3 cặp full ban đầu mô tả **cả
phương án mask+repack**. Không tách/cộng phần trăm giữa các lô khác thời điểm như
một ước lượng nhân quả chính xác. Image lớn hơn được ghi là chi phí triển khai.
