# Exp2 chính — cold boot không chờ honeydata

Chọn ngày 2026-10-25 từ [trial](../../../trial/exp2/no_honeydata_wait_20261025/README.md).
Giữ **toàn bộ 3 lượt** full Exp2 của nhánh tối ưu; SHA-256 từng file và nguồn ở
`promotion.json`. Không gộp với 6 lượt WSL tại thư mục cha.

Phương pháp: KVM, qcow2 CoW, 2048 MiB/1 vCPU, blocking, 125 gói; probe readiness
cả :11111 và :22. **Chi tiết ngoài bài:** Debian/systemd và mask
`rcd-honeydata.service` trong image riêng vì Exp2 không LLM, bỏ chờ ISO không tồn tại.
Sửa offline qua raw rồi repack qcow2 cũng đổi layout/compression; base image mới
~1.1 GiB thay 351 MiB. Hiệu quả là của cả phương án; control repack ghi ở trial.
Không dùng suspended snapshot hay prewarm. Image gốc giữ nguyên.

Số liệu/kết luận chính thức: [docs/results.md](../../../../docs/results.md).
N hiện tại 3, đích 100; toàn bộ lượt tiếp theo phải cùng image và điều kiện host.

```bash
docker exec rcd-lab bash /work/lab/vm/build_exp2_no_honeydata.sh  # một lần nếu chưa có image
python -m rcd.netexp.run_exp2 --reps 100
python -m rcd.netexp.analyze_exp2
```
