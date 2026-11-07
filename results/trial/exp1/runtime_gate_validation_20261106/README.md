# Kiểm guard vận hành — 2026-11-06

Không phải thí nghiệm phương pháp hoặc mẫu chính thức. Chính sách chung ở
`experiments/measurement_limits.json`,áp dụng giống mọi plaintextarm/control.
Unit/regression: boundary,missing sensor,cooling dwell reset,bounded wait,
stop wholelab,quarantine cảblock,resume không nhận invalidattempt.

Livepreflight gồm một lượt originalbaseline one/nosat250request ở sensor thật,
kiểm source/image/resources/CLI/CPUlock/raw; hai fault-injection dùng sensorfile
riêng để chứng minh startup gate không phát traffic và vượt ngưỡng đang chạy
kill lab thật. Fakes chỉ monkeypatch process validator,không sửa source/env
của process campaign chính thức. Giữ rejected evidence ở trial.

`validate_and_launch.py` chỉ launch canonical officialrunner sau các assert
preflight và sourcehash thành công. Officialroot:
`results/official/exp1/paper_baseline_locked_20261106`;không nhập rawpreflight.
Temperature chỉ cho điều kiện vận hành;không xuất vào bảng/plot kết quả chính thức.

## Đã xác minh

Preflightlive đãpass mọiassert:original admitted250request,allocation/
images/CLI/CPUlock/raw đúng;startup không pháttraffic;midworkload killlab
thật và không nhậnmetacomplete;fake sensor gỡ,sourcekhôngđổi;metricschema
không có operationalfields. [Receipt](verification.json). Canonicalrunner
chạy trong processmới,không nhập bất kỳpreflightsample nào vào official.
