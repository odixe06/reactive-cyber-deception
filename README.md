# Reactive cyber deception — rebuild

Rebuild of Beltrán-López et al., *"Reactive cyber deception: Stealth-based adaptive redirection to on-demand honeypots with AI-driven data generation"*, Computer Networks 281 (2026) 112203.

- SDN stealth TCP redirection (Ryu + Open vSwitch + Snort) with sequence/ack/timestamp translation and restore
- On-demand KVM clones from a victim machine image (qcow2 copy-on-write), honeydata injection
- LLM honeydata (Gemini and open models self-hosted on Kaggle) evaluated with FC / CC / SS
- Experiments 1–4 in Docker and on Kaggle. Exp4 has an audited PC baseline under a fixed CPU quota and RAM cap. Pi 4 equivalence remains unverified.

Start with [CONTEXT.md](CONTEXT.md), then [handover](docs/operation/handover.md) for running jobs.
Use the [experiment index](experiments/README.md) for source and protocols, the
[run layout](results/README.md) for artifact paths, and the [official index](results/official/README.md)
for current campaigns and their matched controls. Reports and limitations are summarized in
[results](docs/results.md). [Classification](results/classification.json) records cohort membership.

| Location | Contents |
|---|---|
| [experiments/](experiments/README.md) | Protocol, entry point, configuration and report links for each experiment |
| [docs/](docs/README.md) | Setup, runbook, paper comparison, analysis and operation receipts |
| [results/](results/README.md) | Audited outputs, trials and provenance |
| [scripts/](scripts/README.md) | Host setup, audits, backups and Kaggle tools |
| [submission/demo/](submission/demo/README.md) | Demo guides, launchers and result summaries |
| `controller/`, `ids/`, `lab/`, `rcd/`, `services/` | Shared runtime and libraries |

`archive/` chứa tài liệu cũ cục bộ. `results/live/` dùng cho output tạm của stack.

## Khôi phục từ backup

[Hướng dẫn khôi phục lần đầu](docs/operation/backup-20261030-v2/RESTORE.md).
[Backup full mã hóa 15/11](docs/operation/backup-20261115-full/RESTORE.md).
[Backup evidence Exp2–4 ngày 22/11](docs/operation/backup-20261122-evidence/RESTORE.md).
Git chứa source, cấu hình, báo cáo và evidence được version hóa.
Repo GitHub hiện công khai. PCAP và runtime lớn có chỉ mục khôi phục riêng.
`.env` và credentials thật do user lưu riêng.
