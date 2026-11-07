# Hiệu chuẩn hai cách rule Exp1 — 2026-11-05

Mục đích: giải quyết xung đột Listing 1 (`by_dst,count100,seconds60`) và ca hai
attacker cùng kích hoạt ở gói100. User yêu cầu thử cả hai và chọn cách sát bài.
Thiết kế/nguồn: [baseline reconstruction](../../../../docs/analysis/exp1-baseline-reconstruction-20261105.md).

**Không phải baseline redirection:** dùng controller rebuild hiện tại với
`react:false` để quan sát detector độc lập; không dùng số RTT/CPU/RAM này làm
kết quả phương pháp. Không chạy source tác giả trong bước hiệu chuẩn này.

- `shared`: một rule/SID như Listing 1, đếm chung đích victim.
- `separate`: rule riêng source/SID mỗi attacker, giữ by_dst/100/60.
- Hai client đồng thời, 250 request mỗi client, payload repo, gửi ngay sau reply.
- Chọn theo lịch alert/coverage từng flow 100/200; không chọn theo RTT đẹp.
- 20 cặp, đảo thứ tự theo rep; fresh IDS/controller mỗi run. Ghép alert_seq
  vào PCAP để tránh counter controller bị lệch do delay alert.
- Phần cứng/image/source hash tại manifest mỗi root; compose.exp1-fixed.yaml
  áp cùng ngân sách user đã chốt. Kiểm actual allocation.json từng run.

## Pilot

`smoke/` (không nhận): một arm shared đã chạy, đủ 250 reply/client nhưng PCAP
chỉ có 247 PA unique/client, alert cuối không ghép được. Chưa kết luận do drop
capture hay cơ chế flush đến khi pilot sửa xác nhận. Raw giữ nguyên.

`smoke_drain/`: chờ thêm 2 s sau workload trước SIGINT tcpdump; cả hai arm đều
đủ250 PA unique/client và mọi alert ghép được. Đây là sửa instrumentation sau
phase request, không pacing. N=1/arm: shared a1=[100], a2=[50,150,200,250];
separate cả hai=[100,200]. Không chọn chỉ dựa N=1; confirmation xem dưới.
Trạng thái ở [handover](../../../../docs/operation/handover.md).

## Xác nhận và lựa chọn

`confirmation/`: đã hoàn tất **20 lượt/arm**, 40 lượt tổng. Đã đọc lại PCAP,
tính lại mọi dòng summary, kiểm allocation từng run và SHA256 source snapshot.
Mọi lượt đủ250 PA unique mỗi client, không alert nào thiếu mapping.

| Rule | N | Cả hai flow đúng lịch100/200 | Tổng alert |
|---|---:|---:|---:|
| shared | 20 | 0/20 | 100 |
| separate | 20 | 20/20 | 80 |

Chọn **separate** để dựng baseline; shared không dùng trong baseline. Cả hai
bộ hiệu chuẩn vẫn ở trial, không chuyển số RTT/CPU detector-only thành kết quả
baseline redirection. `confirmation/verification.json` lưu receipt kiểm artefact;
`summary.json` giữ từng lượt, `source/` giữ source và `allocation.json` mỗi run.
Đây là đúng lịch detector, chưa chứng minh redirect hay stealth thành công.

## Chạy lại

```bash
taskset -c 8-15 /home/odixe/Tools/miniconda3/envs/rcd/bin/python scripts/run_exp1_rule_probe_20261105.py --reps 20 --out results/trial/exp1/paper_rule_selection_20261105/confirmation
```

Mỗi root giữ manifest bất biến; source/image thay đổi phải dùng root mới.
Run lỗi dừng campaign, giữ evidence; chưa đủ capture không tính là lượt hợp lệ.
Script không lọc run lệch lịch rule: đó chính là outcome cần báo.
