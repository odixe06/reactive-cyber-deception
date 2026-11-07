# Ứng viên căn đồng hồ TCP timestamp

T+H+L + `ts_wallclock: true`, chỉ đổi flag so full ứng viên. Module sẵn có trong
tcpstate; chưa chọn làm phương pháp cuối. Pilot23 đo clock residual vài ms sau
handover dù fingerprint/options giữ. So pre-fit residual và control, kiểm
correctness/route/retrans/latency; không coi giữ timestamp là đồng hồ đã kín.
Commands/protocol ở docs/runbook.md và docs/analysis/exp1-ablation-protocol-20261105.md.
