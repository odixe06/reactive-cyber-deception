# Rà context và GitHub sync — 2026-11-13

User yêu cầu sửa tài liệu lỗi thời và push mọi thay đổi hiện tại lên repo private
`odixe06/reactive-cyber-deception`, nhánh `main`. Base remote trước sync:a542b5d.

## Phạm vi

Version toàn bộ tracked changes và file mới không bị ignore trong các đường dẫn
active:source/config/tests/helpers, reports, frozen snapshots và log kết quả.
Giữ các deletion `.claude/skills/` và `CLAUDE.md` đã có từ trước; hướng dẫn/skill
project chính còn ở `AGENTS.md` và `.agents/skills/`. Không tự khôi phục bản trùng.
Không đọc/index/stage `archive/` theo rule dự án; thư mục đó vẫn local.
`.env`, credentials, PCAP/runtime/cache đang ignore không nằm trong Git push.
Không tạo Release runtime mới trong task sync Git; Release30/10 giữ nguyên.

## Chỉnh tài liệu hiện hành

- CONTEXT/index dẫn tới kết quả/registry trước recipe chạy; trạng thái không nhân bản vào index.
- README/experiments/runbook bỏ trạng thái chờ baseline/ablation đã hoàn tất.
- Setup cập nhật kernel43, link backup30/10 và phạm vi snapshot lịch sử.
- Architecture/fidelity đối chiếu actual source:module path, ICMPcache đã có,
  rule separate/by_dst,250message,N20,VM2048MiB; phân biệt B1CRIU/authorcore/full.
- Demo dùng Python path hiện hành, B1CRIU và matchedcontrol, fullvalidation14;
  không xem quota30% như Pi4 đã calibration hoặc sessionPCAP như nội dungapp đúng.
- Snapshot raw/source/report đã đóng băng không sửa theo trạng thái mới;
  phân loại chính thức/trial luôn qua `results/classification.json`.

## Kiểm

[Secret scan](secret-scan.json):tracked+untracked active, không follow symlink;
provider token patterns và exact credential từ .env, không xuất giá trị secret.
Scan heuristic không phải chứng minh tuyệt đối không còn secret.
Fullsuite334testsPASS; `git diff --check` sạch. Linkcheck/currententrypoints và
kết quả commit/push được ghi trong receipt cùng thư mục khi hoàn tất.

Hai checkout MemGuard lồng nhau đã version52file nguồn/build metadata dạng file
thường, không gitlink. [Upstream commit và SHA](nested-source-snapshots.json)
giữ patch Linux7 cục bộ; không đưa nested `.git` vào repo. Git có thể vẫn báo hai
thư mục embedded repo là untracked dù nội dung snapshot đã có trong index.

Các commit source và evidence tách riêng; receipt ghi SHA remote đã kiểm.

## Kết thúc

Source`e154cdf`, evidence`51ad147`, docs`7db4359` đã push và đối chiếu
HEAD=remote main. [Receipt](receipt.json) ghi SHA đầy đủ và phạm vi; commit cuối
chỉ lưu receipt/handover/session-log, không thay source hay raw. Không cần việc tay.
