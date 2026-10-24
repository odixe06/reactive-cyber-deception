# CONTEXT — chỉ mục (đọc đầu mỗi phiên)

Rebuild bài báo **"Reactive cyber deception: Stealth-based adaptive redirection to on-demand honeypots with AI-driven data generation"** (Beltrán-López et al., Computer Networks 281, 2026, 112203; PDF ở repo root). Repo private: <https://github.com/odixe06/reactive-cyber-deception>.

File này **chỉ là chỉ mục**: không ghi quyết định, trạng thái hay lệnh. Mỗi loại nội dung có một nơi duy nhất (quy tắc: skill `project-docs`). Theo yêu cầu backup trước khi xóa local (2026-10-24), chỉ mục, agent instructions, skill và helper cũng được lưu trên GitHub private; dữ liệu lớn/runtime ở Release, xem hướng dẫn khôi phục bên dưới.

## Đọc theo thứ tự

1. [docs/operation/handover.md](docs/operation/handover.md) — **bàn giao**: trạng thái lúc dừng phiên trước, việc đang chạy, việc tiếp theo, việc tay của user.
2. [docs/decisions.md](docs/decisions.md) — quyết định đã chốt với user.
3. [docs/fidelity-audit.md](docs/fidelity-audit.md) — từng mục bài vs rebuild.
4. [docs/findings.md](docs/findings.md) — phát hiện đã kiểm chứng (đừng khám phá lại).
5. Theo việc đang làm:
   - [docs/runbook.md](docs/runbook.md) — chạy lại thực nghiệm, công cụ test.
   - [docs/results.md](docs/results.md) — kết quả chính thức, tiến độ.
   - [docs/llm-hosting.md](docs/llm-hosting.md) — LLM qua API, tự host Kaggle T4.
   - [docs/deviations.md](docs/deviations.md) — lựa chọn khi bài bỏ ngỏ.
   - [docs/demo.md](docs/demo.md) — demo bằng tay để quay video.

## Vận hành ([docs/operation/](docs/operation/))

- [handover.md](docs/operation/handover.md) — viết lại mỗi lần dừng phiên.
- [kaggle-runs.md](docs/operation/kaggle-runs.md) — sổ kernel dự án đã push; chỉ theo dõi các kernel này.
- [restart.md](docs/operation/restart.md) — lệnh kiểm tra / khởi động lại.
- [session-log.md](docs/operation/session-log.md) — nhật ký các phiên.
- [backup-20261024/RESTORE.md](docs/operation/backup-20261024/RESTORE.md) — tải backup, kiểm SHA-256, khôi phục dự án/runtime; bằng chứng xác minh trong cùng thư mục.

## Dữ liệu kết quả

- [results/official/README.md](results/official/README.md) — kết quả chính thức, đối chứng ghép với lần chạy nào.
- [results/trial/README.md](results/trial/README.md) — lượt thử / sai kỹ thuật: thuộc thí nghiệm nào, sai gì.

## Tài liệu khác

[docs/README.md](docs/README.md) (mục lục docs) · [docs/architecture.md](docs/architecture.md) · [docs/setup.md](docs/setup.md) · [docs/results-trial.md](docs/results-trial.md) · [docs/improvements.md](docs/improvements.md) · [docs/paper/summary.md](docs/paper/summary.md) · [docs/paper/upstream-code-analysis.md](docs/paper/upstream-code-analysis.md)

## Skill (Claude `.claude/skills/`, Codex `.agents/skills/`)

- `project-docs` — nơi ghi từng loại nội dung, việc phải làm khi bắt đầu / kết thúc phiên.
- `kaggle-notebook` — account, quota, push / pull, sổ kernel.
- `kaggle-llm-hosting` — tự host model của bài trên 2×T4, benchmark cấu hình.

Script dùng chung: `scripts/kaggle/` (helper Kaggle), `scripts/kaggle_watch.py`; đã đưa vào backup/repo theo yêu cầu 2026-10-24.
