# Exp2: image không đợi honeydata

**Đã chọn làm chính thức 2026-10-25** sau 3 cặp full Exp2. Mask
`rcd-honeydata.service` trong bản sao golden image dành riêng Exp2 không LLM.
Image gốc không đổi; image mới `lab/images/victim-no-honeydata.qcow2`.

Image được convert qcow2→raw để sửa offline qua loop mount, rồi đóng gói lại
qcow2. Bước này cũng đổi layout/compression: file mới khoảng 1.1 GiB, gốc 351 MiB;
không gọi toàn bộ mức giảm thời gian là tác dụng độc lập của mask khi chưa kiểm
control repack. KPI#1 overlay/RSS vẫn được đo; footprint base image lớn hơn phải
được tính khi triển khai nhiều asset. Không nén lại image đã đo rồi gộp cùng lô.

Ngoài bài: guest Debian/systemd và dịch vụ đợi ISO là lựa chọn rebuild. Bài Exp2
không dùng LLM/honeydata; tối ưu này bỏ overhead của tính năng không chạy trong
Exp2, giữ KVM cold boot + qcow2 CoW, 2048 MiB/1 vCPU, readiness cả :11111 và :22.
Không dùng suspended snapshot/prewarm, không bỏ kiểm dịch vụ và không đổi blocking.

So paired với golden gốc trên host native. Đo boot-only để chẩn đoán, sau đó full
Exp2 125 gói để kiểm alert, handover, loss/RST và KPI#2. Mọi lượt giữ trong trial;
không chọn chỉ lượt dưới khoảng 4.8 s của Fig. 5.

```bash
docker exec rcd-lab bash /work/lab/vm/build_exp2_no_honeydata.sh
PY=/home/odixe/Tools/miniconda3/envs/rcd/bin/python
$PY -m rcd.netexp.run_exp2 --reps 3 --out results/trial/exp2/no_honeydata_wait_20261025/full --golden-image /work/lab/images/victim-no-honeydata.qcow2
```

## Kết quả và lựa chọn

Cả 3 lượt gốc và tối ưu giữ trong trial; toàn bộ 3 lượt tối ưu được chuyển sang
[kết quả chính thức](../../../official/exp2/no_honeydata_wait/README.md), không lọc.
Số liệu TB ± SD, readiness/KPI/RST và giới hạn blocking ở
[docs/results.md](../../../../docs/results.md#exp2--phương-án-chính-từ-2026-10-25).
`full/rounds.csv` có từng lượt; `full_session/conditions.json` kiểm đồng hồ, CPU và
việc tạm dừng/tự tiếp Gemini. `image_build.log` giữ hash image gốc và image mới.
