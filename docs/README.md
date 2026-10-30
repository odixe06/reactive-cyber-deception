# Tài liệu

Đầu mối ngữ cảnh: đọc [bàn giao](operation/handover.md) trước, rồi
[quyết định](decisions.md), [kết quả chính](results.md), [tổng hợp trial](results-trial.md).
Trước khi thử lại: đọc [bài học rút ra](lessons-learned.md), gồm nguyên nhân lỗi
đã biết, điều chưa xác định và cách tránh lặp lại.
Trạng thái vận hành chỉ ghi tại `operation/`; số đo giữ tại bảng kết quả và
artefact tương ứng, kỹ thuật ngoài bài tại [deviations.md](deviations.md).
`CONTEXT.md`/agent instructions/skills là file local, không cần để đọc tài liệu dự án.

| File | Nội dung |
|---|---|
| [operation/handover.md](operation/handover.md) | **Bàn giao**: trạng thái lúc dừng phiên, việc đang chạy, việc tiếp theo, việc tay |
| [operation/session-close-20261027.json](operation/session-close-20261027.json) | Receipt dừng: process/container, test, nguồn Git đã push và Notion verification |
| [operation/kaggle-runs.md](operation/kaggle-runs.md) | Sổ kernel Kaggle dự án đã push |
| [operation/kaggle-cli-upgrade-20261027.md](operation/kaggle-cli-upgrade-20261027.md) | Nâng CLI hai env, tương thích helper/skill RCD và Mobihet |
| [operation/incidents.md](operation/incidents.md) | Sự cố vận hành; tách khỏi lỗi kỹ thuật |
| [operation/restart.md](operation/restart.md) | Lệnh kiểm tra / khởi động lại |
| [operation/session-log.md](operation/session-log.md) | Nhật ký các phiên |
| [decisions.md](decisions.md) | Quyết định đã chốt với user |
| [results.md](results.md) | **Kết quả chính thức** (trung bình qua các lần thử) so với bài |
| [fidelity-audit.md](fidelity-audit.md) | Rà soát từng mục so với bài: giống / lệch bắt buộc / đã sửa / bỏ |
| [findings.md](findings.md) | Phát hiện đã kiểm chứng (mạng, CRIU, Exp3, Kaggle) |
| [lessons-learned.md](lessons-learned.md) | Cách đã thử, thành công/thất bại, nguyên nhân có bằng chứng và cách tránh lặp lại |
| [results-trial.md](results-trial.md) | Tổng hợp trial, phương án thử, kết luận chọn/không chọn và dữ liệu lịch sử |
| [runbook.md](runbook.md) | Lệnh chạy lại mọi test + công cụ dùng để test |
| [demo.md](demo.md) | Demo bằng tay từng thực nghiệm (để quay video) |
| [setup.md](setup.md) | Cài môi trường: Docker, Compose plugin, conda `rcd`, image |
| [architecture.md](architecture.md) | Kiến trúc rebuild, ánh xạ Fig. 1/Fig. 3 sang container, luồng handover |
| [deviations.md](deviations.md) | Lựa chọn khi bài bỏ ngỏ / chỗ lệch so với bài, kèm lý do |
| [llm-hosting.md](llm-hosting.md) | LLM qua API (quota đo được) và tự host Kaggle 2×T4 |
| [improvements.md](improvements.md) | Đề xuất cải tiến (A honeydata, B redirect, C tầng ứng dụng, D clone) — chỉ tham khảo |
| [paper/summary.md](paper/summary.md) | Dossier bài báo: phương pháp, công thức, số liệu cần tái lập |
| [paper/upstream-code-analysis.md](paper/upstream-code-analysis.md) | Phân tích code GitHub của tác giả |
| [paper/measurement-clarifications.md](paper/measurement-clarifications.md) | Đối chiếu PDF: KS/sample chưa rõ, Exp2 without LLM, số Exp4 và scope CPU/RAM |

- [Khôi phục backup 2026-10-24](operation/backup-20261024/RESTORE.md): tải, SHA-256, setup/build và resume; kết quả xác minh ở cùng thư mục.

Checkpoint compact: đọc [bàn giao hiện hành](operation/handover.md) trước tiếp tục; Qwen chi tiết trong [trial README](../results/trial/exp3/qwen3_full_20261026/README.md).

Phân tích nguyên nhân và ma trận test phân biệt: [performance-root-causes.md](analysis/performance-root-causes.md).

Thông số Pi4/1.5–1.8GHz và giới hạn mô phỏng: [pi4-hardware-profile](paper/pi4-hardware-profile.md).

- [Cải tiến theo pipeline, lý thuyết và bằng chứng](analysis/pipeline-improvements-20261027.md).

- [Audit KS: năm câu hỏi, công thức và kiểm nghiệm](analysis/ks-sampling-audit-20261027.md).

- [Đề xuất thay đổi pipeline và references](analysis/pipeline-safety-references-20261027.md) —3moduleNOTRUN,threatmodel/đối chứng/kế hoạch.
- [Notion publication và kiểm chứng](operation/notion-publication-20261027/README.md) —83trial+3proposal,PDF/files/manifest.
- [Nguồn PDF tham khảo và checksum](paper/references/manifest.json).

Kiểm chứng KS trên cohort mới và giới hạn suy luận: [fresh confirmation](analysis/ks-fresh-confirmation-20261027.md).

Receipt kiểm tra phiên tiếp trial giữ pipeline: [session-checks](operation/session-checks-20261027-1757.json).

- [Notion 30/10 đợt 2](operation/notion-publication-20261030-round2/README.md): 5 trial mới và trạng thái P1/P4/P6b.
- [Backup thứ hai 30/10](operation/backup-20261030-v2/RESTORE.md): snapshot độc lập, restore/checksum và phạm vi xác minh.

- [Checkpoint backup v2](operation/backup-20261030-v2/STATUS.md): tiến trình, proof và thứ tự hoàn tất.
