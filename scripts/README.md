# Công cụ dùng chung

Giữ helper backup, clock, isolation, Kaggle và audit đang được regression tests
import (kèm dependency). Script chạy Exp1 mới ở `experiments/exp1/`; mã hóa ở
`experiments/exp1_spe/`. Launchers thử nghiệm một lần đã hoàn tất/chưa được chọn
đưa vào `archive/`, không đọc/tìm mặc định và không dùng tiếp campaign mới.

`lock_cpus.sh`: khóa CPU2–7 và 9 GiB cho container đo, bắt buộc trước mọi trial/đo mạng ([quyết định](../docs/decisions.md)).
