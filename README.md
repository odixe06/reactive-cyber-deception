# Reactive cyber deception — rebuild

Rebuild of Beltrán-López et al., *"Reactive cyber deception: Stealth-based adaptive redirection to on-demand honeypots with AI-driven data generation"*, Computer Networks 281 (2026) 112203.

- SDN stealth TCP redirection (Ryu + Open vSwitch + Snort) with sequence/ack/timestamp translation and restore
- On-demand KVM clones from a victim machine image (qcow2 copy-on-write), honeydata injection
- LLM honeydata (Gemini and open models self-hosted on Kaggle) evaluated with FC / CC / SS
- Experiments 1–4 in Docker (Mininet, KVM and CPU-quota trials; Pi4 equivalence unvalidated)

Start with [CONTEXT.md](CONTEXT.md) and [handover](docs/operation/handover.md); the full [docs index](docs/README.md), [results](docs/results.md), and [runbook](docs/runbook.md) provide details.

Active source/config: [experiments/](experiments/README.md). Exp1 plaintext baseline280,
full280 and ablation840 have completed their audits. Encrypted-protocol baseline B1
has completed120 runs; H2 throughput remains below its performance budget.
Encrypted full/ablation campaigns have not started. Exp2–4 results predate the reset
and remain trial/reference. Current results and limitations live in
[results](docs/results.md); [classification](results/classification.json) controls cohort membership.
Superseded launchers/configs are archived; agents exclude `archive/` from default context/search.

## Khôi phục từ backup

[Hướng dẫn tải, setup, pull/build và tiếp experiment](docs/operation/backup-20261030-v2/RESTORE.md). Dữ liệu lớn/runtime ở GitHub Release private `backup-2026-10-30-v2`; `.env` và credentials thật do user lưu riêng.

Git chứa source/config/docs, reports và log không bị ignore. PCAP/runtime lớn nằm ngoàiGit;
Release30/10 là snapshot lịch sử, không bao gồm các campaign tháng11.
