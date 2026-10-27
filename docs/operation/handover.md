# Bàn giao — 2026-10-27 07:27 UTC+7

**Đã dừng phiên theo yêu cầu user. Không mở thêm thử nghiệm.** Kiểm tại thời điểm
bàn giao: không còn network runner, audit, summary hoặc Kaggle watcher của phiên;
không có Docker container đang chạy. Docker daemon giữ bật. Không có cloud job
mới được tạo trong phiên này. Không cần thao tác tay.

## Đọc tiếp từ đây

1. [Audit KS: năm câu hỏi, D/p và bằng chứng](../analysis/ks-sampling-audit-20261027.md).
2. [Trial KS và các biến thể riêng](../../results/trial/exp1_tls/ks_sampling_20261027/README.md).
3. [Bản đồ cải tiến pipeline: lý thuyết, thực nghiệm, hướng chưa thử](../analysis/pipeline-improvements-20261027.md).
4. [Bài học kỹ thuật](../lessons-learned.md), [bản đồ trial](../results-trial.md),
   [quyết định đã chốt](../decisions.md).

## Công việc hoàn tất

- H2 factorial12 lượt và MQTT18 lượt hoàn tất; path/ACK decomposition đã xong.
  GSO1 bỏ burst nhưng KS chưa đạt; NODELAY đủ3rep mỗi arm không cải thiện KS so
  baseline. Giữ mọi lượt và kỹ thuật ngoài bài trong trial, không promote mới.
- Audit KS trên30 lượt native/proxy và36 lượt VM/WSL, tách cohort. D khớp ECDF
  độc lập; exact/asymp không giải thích phần lớn sai lệch. Sampling/reference
  thay đổi kết quả mạnh; chưa đủ đặc tả để xác nhận hai mẫu/500IPI/aggregation
  của tác giả. Không kết luận công thức bài sai hoặc chọn cách theo p cao.
- Negative IPI ở selector gộp chiều đã đối chứng bằng sorting giữ packet/ties;
  primary bulk không đổi. Time-aligned không đơn điệu ghi N/A; matrix VM cuối
  **20779** phép, thay số tạm21310 trước guard. Raw và official CSV giữ nguyên.
- Khôi phục17control PCAP bị thiếu từ backup, hash khớp; source/evidence
  manifests, snapshot, figure và từng phương án sampling đã lưu.
- Tests: **88 passed in2.48s**. Compile helpers exit0,40Markdown files liên quan
  không có local link thiếu, checksum KS khớp, scan704file không thấy credentials.
  Whitespace check áp dụng source/docs; CSV/log raw giữ nguyên byte.

## Git và dữ liệu

Source: `cce6cf7`; evidence: `36b0c1e`; docs của bàn giao nằm trong commit kết phiên.
Đối chiếu `git log -3 --oneline`, `git status --short` và `git rev-parse HEAD origin/main`
để kiểm bản local/remote cuối cùng. Không version `.env`, agent folders,
`AGENTS.md`, `CLAUDE.md`, `CONTEXT.md` theo quyết định hiện hành.

Native PCAP mới còn **local, ignored**, được khóa SHA trong từng trial; chưa có
Release backup mới cho chúng. Không xóa raw nếu cần tái phân tích. Các control VM
khôi phục đã có trong private backup cũ; [receipt](../../results/trial/exp1_tls/ks_sampling_20261027/restore_report.json).
Source/summaries/docs có version không thay thế raw PCAP.

## Việc để phiên sau — chưa triển khai/chưa chạy

1. Đọc báo cáo audit trước chọn thiết kế KS mới. Giữ primary500IPI/control/mọi
   p>.10 để so hồi quy; không đổi min thành median, threshold hay window để công nhận đạt.
2. Đo publish-call→socket-write để kiểm scheduling MQTT rồi mới thử một event loop.
   Tiêu chí: cùng rate/payload/QoS, ít nhất3cặp mới, mọi cửa sổ/gap/D/p và cost.
3. H2GSO1 + return-shaper headroom5%/10%: cohort matched mới, đo actualcapacity,
   backlog/pathdelay/throughput/KS và repeat controls. Chưa có kết quả phương án này.
4. Nếu bổ sung pre500 cho SSH/NODELAY, phải ghi benign prefix/arming strategy
   ngoài bài, kiểm coverage và báo gap chạm transition; không padding/ghép flow.

Các hướng còn lại và lý do ưu tiên ở pipeline doc. Chỉ tiếp khi user yêu cầu mở
phiên mới. Không resume hai root Pi frozen: public reference4vs1workers đã bị
bác bỏ, guard giữ. Không có Pi thật, không đổi quota Intel thành GHz ARM.
Exp2ACK official và Exp3Qwen/hybrid đã hoàn tất từ phiên trước, không chạy lại.

## Vận hành

Docker bridge stale và raw control thiếu chỉ ở [incidents](incidents.md).
Suspend/mất mạng do ngoại cảnh tách khỏi bài học lỗi kỹ thuật. Native clockOK,
không đổi NTP/clocksource. User từng xác nhận máy rảnh; không quy CPU spike cũ
cho user khi thiếu trace. Không cần manual action để đóng phiên.
