# Tài liệu dự án

Đọc [bàn giao](operation/handover.md) trước, rồi chỉ mở tài liệu cần cho việc
hiện tại. Không đọc/tìm `archive/` mặc định. Dữ liệu lịch sử không phải kết quả
chính thức của campaign mới.

| Tài liệu | Khi cần |
|---|---|
| [decisions.md](decisions.md) | Yêu cầu/ràng buộc đã chốt |
| [experiments](../experiments/README.md) | Source/config/Compose và entrypoint |
| [Rà full Exp1 mã hóa](analysis/exp1-spe-full-review-20261113.md) | Sau B1/120: tính phù hợp F/O/D/A/P, metric mới, suite ứng dụng riêng và protocol pilot F |
| [Suite ứng dụng Exp1 mã hóa](analysis/exp1-spe-application-suite-20261113.md) | Ledger request/completion, pilot D-H2/common B1/F/F+D, bước SSH/MQTT và phạm vi A |
| [A theo IP nguồn](analysis/exp1-spe-a-isolation-20261113.md) | Bốn nhóm SSH-in-TLS, ownership attacker/legit, endpoint/state proof, noA và locked profile |
| [Suite SSH đọc file](analysis/exp1-spe-ssh-suite-20261113.md) | ID/nonce/counter qua cùng SSH-in-TLS, downstream metrics, preflight2 trước pilot12 |
| [SSH performance preflight](analysis/exp1-spe-ssh-performance-20261113.md) | Functional PASS/performance FAIL, replay đỏ, echo mixture/transient và phép so có noD |
| [MQTT receiver witness](analysis/exp1-spe-mqtt-witness-20261113.md) | Same-connection subscribe/publish, ID/hash/full delivery, preflight2 trước B1/F pilot8 |
| [Rà lượt cũ cho full mã hóa](analysis/exp1-spe-prior-runs-review-20261113.md) | Tiền lệ F/D, MQTT byte mapping, hướng bulk SSH, flow identity và giới hạn bằng chứng cũ |
| [Chẩn đoán B1 H2/KS](analysis/exp1-spe-baseline-diagnosis-20261112.md) | Chẩn đoán so control, lỗi retrans highwater, baselineB1/KSdescriptive và probeTCP |
| [Chẩn đoán kernel43/cap3,4GHz](analysis/exp1-kernel43-cap3400-20261107.md) | Feedback loop,3giảthuyết,evidence vàtrialmới trước baseline |
| [Phương án cô lập khác](analysis/exp1-isolation-alternatives-20261107.md) | Root partition/caps nhóm Kaggle, helper/protocol và giới hạn |
| [MemGuard/PMU hybrid](analysis/exp1-memguard-pmu-compatibility-20261107.md) | Event P/E, init failure path, counting-only probe chưa thực thi |
| [Công cụ quạt đúng model](analysis/exp1-fan-control-tools-20261107.md) | Audit hỗ trợ82S9/JMCN,khôngforceEC hoặc suyfan_mode4=maxfan |
| [Chịu ngoại tải Exp1](analysis/exp1-runtime-robustness-20261106.md) | Chọn cấu hình bằng paired challenge/background,không suy4GHz tối ưu từ smoke tests |
| [baseline reconstruction](analysis/exp1-baseline-reconstruction-20261105.md) | Exp1: paper/code, xung đột và lớp bao |
| [baseline timeout/recovery](analysis/exp1-baseline-recovery-20261105.md) | Sự cố, dữ liệupartial, driverfix và protocol chạy lại theo user |
| [timeout diagnosis](analysis/exp1-timeout-diagnosis-20261106.md) | Audit3trial, controlchậm vàphépthửlogging/runtime/capacity |
| [tiến độ khi tạm dừng](analysis/exp1-progress-20261105.md) | Tổng hợp hiện có, N thực và giới hạn |
| [screening8 và đềxuất](analysis/exp1-module-selection-20261105.md) | Đủ8/cell, pairedCI theo boot và lựa chọn module |
| [metric chung Exp1](analysis/exp1-metrics-20261105.md) | Công thức/đơn vị/cửa sổ/unknown, đo baseline trước so full/ablation |
| [module protocol](analysis/exp1-ablation-protocol-20261105.md) | Exp1: mục đích module, metric, thực nghiệm trước chọn |
| [runbook.md](runbook.md) | Lệnh kiểm/chạy hiện hành |
| [results.md](results.md) | Campaign chính thức mới |
| [results-trial.md](results-trial.md) / [registry](../results/classification.json) | Bằng chứng lịch sử/trial |
| [lessons-learned.md](lessons-learned.md), [findings.md](findings.md) | Bài học và kết quả đã kiểm, tránh thử lại mù |
| [fidelity-audit.md](fidelity-audit.md), [deviations.md](deviations.md) | Độ sát bài/lựa chọn rebuild |
| [paper](paper/summary.md) / [measurement](paper/measurement-clarifications.md) | Nội dung bài và định nghĩa phép đo |
| [tài liệu tham khảo](paper/references.md) | Danh mục trích dẫn, mức đã đọc từng nguồn |
| [architecture.md](architecture.md), [setup.md](setup.md) | Kiến trúc/môi trường |
| [demo.md](demo.md) | Quay video bằng runner hiện hành; demo không nhập N |
| [operation/restart.md](operation/restart.md) | Kiểm/khởi động lại |
| [operation/session-log.md](operation/session-log.md) | Lịch sử phiên, chỉ đọc khi cần |
| [llm-hosting.md](llm-hosting.md), [operation/kaggle-runs.md](operation/kaggle-runs.md) | Exp3/Kaggle |
| [backup restore](operation/backup-20261030-v2/RESTORE.md) | Khôi phục dữ liệu/runtime |

Các phân tích chuyên đề khác ở `analysis/`, hồ sơ nguồn ở `paper/`, receipt/
publication/backup ở `operation/`; không cần nạp toàn bộ vào context.

- [Reset raw kernel42](operation/baseline-reset-20261107/README.md) — inventorySHA, metricsreference và kế hoạch freshkernel43.
- [Reset baseline trước đó](operation/baseline-reset-20261106/README.md) — provenance và bài học.

- [Rà context và GitHub sync2026-11-13](operation/github-sync-20261113/README.md) — scope Git, kiểm secrets/link/test và receipt push.
- [Sync sau A preflight2026-11-13](operation/github-sync-20261113-evening/README.md) — checkpoint phiên khóa, source/evidence/docs mới và verification GitHub.

- [Rà nhiễu phần cứng full mã hóa 2026-11-15](operation/full-hardware-audit-20261115.json) — telemetry640run, package throttle/hostswap; đối chiếu và giới hạn tại findings.

- [Backup/restore full mã hóa 2026-11-15](operation/backup-20261115-full/RESTORE.md) — privateRelease, SHA và dọn raw local sau verify.
