# Exp4 — baseline PC giới hạn tài nguyên

## Phạm vi

Tái dựng §4.5 từ TCP core tác giả qua adapter Exp1, Snort Listing 1, 120
yêu cầu TCP và netem 150 ms. Campaign dùng quota Ryu 0,13 core Intel, trần
4 GiB và 40 ICMP request/s cho điều kiện saturated.
[Ước lượng phần cứng và giới hạn](../../docs/paper/pi4-hardware-profile.md).

## Source và cấu hình

| Mục | Vị trí |
|---|---|
| Phép đo và guard | [Runner](run.py), [protocol](protocol.json) |
| Stack và detector | [Compose](compose.yaml), [Listing 1](snort.rules) |
| Báo cáo | [Audit và plot](report.py) |
| Trial envelope Pi | [Runner](pi_profile.py), [host](pi_host.sh), [campaign](pi_campaign.sh), [overlay](compose.pi.yaml) |
| Trial trước | [Legacy runner](../../rcd/netexp/run_exp4.py), [danh mục trial](../../results/trial/README.md) |

## Chạy lại

Dùng [runbook Exp4](../../docs/runbook.md#exp4--baseline-pc) để chọn tải trong
pilot, sau đó khóa profile trước 20 cặp official. Guard đối chiếu host,
cgroup, image, source, boot và tải nền.

[Lượt Full](../../docs/runbook.md#exp4-full-một-lượt) dùng cùng profile PC
và tải nền để đo controller Exp1 Full trong một trial riêng.
[Batch Full hai tải](../../docs/runbook.md#exp4-full-đủ-hai-tải) dùng 20 cặp
và cùng thứ tự tải với baseline.

## Kết quả và lượt chạy

Đã audit 20 lượt mỗi điều kiện. [Báo cáo](../../results/official/exp4/baseline_pc_q013_kernel44_20261122/REPORT.md)
ghi số liệu và độ ổn định thực đo. Lượt ở `one_<nosat|sat>_rN/`.
`manifest.json` ghi cấu hình khóa. `admitted.json` ghi metric và SHA raw.
[Cấu trúc results](../../results/README.md).
