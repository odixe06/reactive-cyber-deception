# Reactive cyber deception — rebuild

Rebuild of Beltrán-López et al., *"Reactive cyber deception: Stealth-based adaptive redirection to on-demand honeypots with AI-driven data generation"*, Computer Networks 281 (2026) 112203.

- SDN stealth TCP redirection (Ryu + Open vSwitch + Snort) with sequence/ack/timestamp translation and restore
- On-demand KVM clones from a victim machine image (qcow2 copy-on-write), honeydata injection
- LLM honeydata (Gemini, GroqCloud; self-hosted models planned) evaluated with FC / CC / SS
- Experiments 1–4 of the paper in Docker (Mininet testbed, KVM, cgroup-emulated Raspberry Pi 4)

Start with the docs index [docs/README.md](docs/README.md), results in [docs/results.md](docs/results.md), how to rerun in [docs/runbook.md](docs/runbook.md).

## Khôi phục từ backup

[Hướng dẫn tải, setup, pull/build và tiếp experiment](docs/operation/backup-20261024/RESTORE.md). Dữ liệu lớn/runtime ở GitHub Release private `backup-2026-10-24`; `.env` và credentials thật do user lưu riêng.
