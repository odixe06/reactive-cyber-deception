# Reactive cyber deception — rebuild

Rebuild of Beltrán-López et al., *"Reactive cyber deception: Stealth-based adaptive redirection to on-demand honeypots with AI-driven data generation"*, Computer Networks 281 (2026) 112203.

- SDN stealth TCP redirection (Ryu + Open vSwitch + Snort) with sequence/ack/timestamp translation and restore
- On-demand KVM clones from a victim machine image (qcow2 copy-on-write), honeydata injection
- LLM honeydata (Gemini, GroqCloud; self-hosted models planned) evaluated with FC / CC / SS
- Experiments 1–4 of the paper in Docker (Mininet testbed, KVM, cgroup-emulated Raspberry Pi 4)

Start with [CONTEXT.md](CONTEXT.md) and [handover](docs/operation/handover.md); the full [docs index](docs/README.md), [results](docs/results.md), and [runbook](docs/runbook.md) provide details.

Active experiments: [experiments/](experiments/README.md). Exp1 full method is selected; kernel43 runtime validation
precedes a fresh baseline and the remaining ablation pilots. All historical raw is trial/reference;
fresh official campaigns start after protocol freeze. See [classification](results/classification.json).
Superseded launchers/configs are archived; agents exclude `archive/` from default context/search.

## Khôi phục từ backup

[Hướng dẫn tải, setup, pull/build và tiếp experiment](docs/operation/backup-20261024/RESTORE.md). Dữ liệu lớn/runtime ở GitHub Release private `backup-2026-10-24`; `.env` và credentials thật do user lưu riêng.
