# Công cụ dùng chung

Giữ helper backup, clock, isolation, Kaggle và audit đang được regression tests
import (kèm dependency). Runner và publisher theo
[mục lục experiment](../experiments/README.md). Launchers thử nghiệm một lần đã hoàn tất/chưa được chọn
đưa vào `archive/`, không đọc/tìm mặc định và không dùng tiếp campaign mới.

`exp2_host_setup.sh`: một lệnh cho toàn bộ khóa host Exp2 (gọi các script dưới theo thứ tự, [runbook](../docs/runbook.md) mục Exp2).

`lock_cpus.sh`: khóa CPU2–7 và 9 GiB cho container đo, bắt buộc trước mọi trial/đo mạng ([quyết định](../docs/decisions.md)).
