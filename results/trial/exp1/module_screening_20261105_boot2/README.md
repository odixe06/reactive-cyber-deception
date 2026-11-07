# Screening module — tiếp sau reboot, trial

User đổi pilot/screening từ20 xuống khoảng6–8lượt; chọn8. Giữ4block hoàn chỉnh
r1–r4 của module_screening_20261105, chạy tiếp4block r5–r8 tại đây,104run. Một
block chạy đủ26cấu hình, mỗi cấu hình1lượt, benchmark tuần tự. Chưa official.

Cùng45file inventory, method/workload/rule/image/profile giữ nguyên; chỉ runner
scheduling và sampling-policy protocol đổi. Reboot được ghi riêng trong manifest,
liên kết parent manifest SHA256 và inherited reps; không sửa parent raw/source.
Partialblock5 cũ (1complete+1chưa finalize) giữ tham khảo, không import riêng
nhánh đó vào so sánh cân bằng. Methodfail trong fullblock vẫn giữ.

Phân tích riêngN4 mỗi boot, paired trong từng block, không trộn boot thành một
cohort giả đồng nhất. Chọn module dựa lợi ích đáng kể quan sát được ở attacker;
CPU savings hoặc cải thiện nhỏ không đủ. Không cố ghép mọi module đã thử.
Official20lượt/cell đủ6ca là phase sau chọn full và ablation, dùng dữ liệu mới.

Đã kiểm image/kernel/clocksource/python/packages giống boot trước;43measurement/
profile sources không đổi. CPU2/2GiB controller,CPU4–7/6GiB lab,CPU4–7/1GiB IDS;
không đổi governor/C-state/NTP. IDS DAQ instrumentation vẫn áp mọi nhánh.

Runner: python -m experiments.exp1.run --stage screening --continue-from results/trial/exp1/module_screening_20261105 --out results/trial/exp1/module_screening_20261105_boot2
