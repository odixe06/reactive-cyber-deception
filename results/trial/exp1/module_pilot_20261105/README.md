# Trial module pilot Exp1 — 2026-11-05

Mục đích: kiểm ứng viên T/H/L và phép đo trước thực nghiệm lặp/chọn full cuối.
23 run, mỗi ứng viên seq/nosat + two/sat + echo-ID seq/nosat; controls tương ứng.
N=1 chỉ smoke/instrumentation; không chọn full/ablation cuối từ pilot này.
Thư mục mang tên ablation hiện chỉ là ứng viên bỏ một nhóm, chưa chốt thiết kế
ablation chính thức. Giữ mọi failure/hồi quy.

Cùng baseline paper+code/rule/pacing/topology, CPU/RAM/image cố định;30 ICMP
sources,56 byte,2000 request/s ở sat. Primary250 request/client; probe echo-ID
bổ sung giống nhau cho mọi ứng viên. Seed20261105.

Runner: python -m experiments.exp1.run --stage pilot --out results/trial/exp1/module_pilot_20261105
manifest/source lưu source/config/images/host boot; allocation.json từng run.
Control mapping riêng; mean±SD/N tại đơn vị run. Success marker chỉ runner
hoàn tất, cần audit artefact trước kết luận module.
