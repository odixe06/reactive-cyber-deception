# Nâng Kaggle CLI — 2026-10-27

Theo yêu cầu owner: nâng CLI trong `rcd` và `nckh`, cập nhật workflow cả RCD và Mobihet.
Latest stable xác minh ngày 27/10: **2.2.5** tại
[release chính thức](https://github.com/Kaggle/kaggle-cli/releases/tag/v2.2.5).

## Thay đổi và kiểm chứng

| Môi trường | Python | Kaggle trước → sau | Phụ thuộc khác | Kiểm tra |
|---|---|---|---|---|
| `rcd` | 3.11.17 | 2.2.4 → 2.2.5 | không đổi | `pip check` exit0; 93 test PASS |
| `nckh` | 3.12.15 | 2.2.4 → 2.2.5 | không đổi | `pip check` exit0; helper suite 29 PASS mỗi cây skill |

`kagglesdk` giữ 0.1.38, `certifi` giữ 2026.10.23, đáp ứng yêu cầu mới.
So sánh toàn bộ inventory trước/sau xác nhận chỉ `kaggle` thay đổi.
Hai `environment.yml` pin `kaggle==2.2.5`; không đổi torch/CUDA/scientific dependencies.

Bằng chứng: [inventory/plan/pip check/API](../../results/logs/operation/kaggle_upgrade_20261027/).
CLI `--version` của cả hai env trả `Kaggle CLI 2.2.5`.
Skill entrypoint cả bốn cây qua `quick_validate.py`.
Mobihet giữ các thay đổi chưa commit sẵn có; tác vụ này không stage/commit/push/Git/DVC/backup dự án đó.

## Workflow mới

Theo [changelog 2.2.5](https://github.com/Kaggle/kaggle-cli/blob/v2.2.5/CHANGELOG.md):

- CLI output có streaming/resume, timeout đọc, kiểm HTTP/size; không còn mô tả hành vi tải cũ như hiện trạng.
- `pull/output/status/files/logs` tôn trọng `<owner>/<slug>/<version>`. Dùng version cố định khi thu bằng chứng.
- `kernels push --no-run` chỉ lưu source thành phiên bản mới, không hủy worker. Giữ GUARD/budget/stall và hướng dẫn stop tay.
- CLI vẫn xử lý một trang output mỗi lần gọi, mặc định 20 file. Helper vẫn cần cho all-page traversal, parallel và gate file thiếu.
- Quota CLI có UTC offset; không suy account quota từ global login khi cần account khác.

Đã sửa helper `pull_kernel_output.py` ở RCD và hai cây skill Mobihet: trước đây parse rồi
bỏ version, có thể tải latest khi yêu cầu historical. Nay chuyển `7` thành SDK label `v7`
ở **mọi trang**, log ghi UTF-8. Regression test dùng schema SDK thật và hai trang giả,
đã thất bại trước sửa và đạt sau sửa. Test HTTP hiện có vẫn kiểm short body, Range resume,
server bỏ qua Range và sai Content-Range. Không coi inventory tải về là chứng minh đủ output
theo thiết kế thí nghiệm; vẫn đối chiếu expected artifacts.

Các bảng throughput và sự cố CLI tháng 9/đầu tháng 10 trong reference giữ nhãn lịch sử;
chưa benchmark tốc độ 2.2.5. Metadata SDK có thể vẫn chờ mạng lâu; timeout output mới
không bảo đảm quota/status/auth hết treo. Các lần timeout chỉ ghi vận hành, không kết luận
kernel thất bại hay thuật toán sai.

## Không trộn nâng cấp vào phép đo

H2 runner được dừng đúng ranh giới trước lượt mới, không có workload/capture đang đo;
nâng package xong đã `SIGCONT`. Receipt ghi thời gian/PID/trạng thái:
[package_pause.json](../../results/trial/exp1_tls/headroom_session_20261027/package_pause.json).
Core network source/images giữ nguyên trong cohort.

Live token-only quota đọc thành công trong cả hai env, username đúng account yêu cầu.
Cả hai env đọc status phiên bản1 của kernel dự án thành công: COMPLETE.
RCD helper mới pull đúng `/1`, exit0:26files/0missing/~5MiB; đủ20CSV×1000ID và summary.
[Bằng chứng pull](../../results/trial/exp3/quality_eval_20261027/pull_receipt.json).
Global OAuth credentials SHA-256 trước/sau kiểm tra bằng nhau (chỉ lưu boolean).
Một số status/auth đọc khác timeout; lỗi phụ thuộc mạng, không kết luận version mới lỗi.

## Bài học vận hành

1. Release đã sửa API historical version nhưng helper riêng có thể tiếp tục bỏ version.
   Kiểm request trên từng trang, không chỉ kiểm CLI version hay số file tải.
2. Đánh giá helper theo tính năng còn thiếu của CLI mới; không sao chép lý do hiệu năng/lỗi cũ
   thành kết luận hiện tại. Chưa có benchmark mới thì ghi rõ chưa đo.
3. Dry-run và inventory toàn env giúp chứng minh nâng tooling không kéo theo thay torch,
   scipy hay package đo mạng. Tạm dừng ở ranh giới lượt để không nhiễu capture.
