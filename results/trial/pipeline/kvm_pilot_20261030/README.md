# KVM pilot P1/P2/P3 — 2026-10-30

Nhóm **đổi pipeline**, pilot chức năng: N=1 mỗi ca, **không phải đo hiệu năng**. Readiness có thể bị nhiễu
vì chạy song song phân tích P5 offline trên host. Chạy trong `rcd-lab` với `clone_manager` thật,
QEMU-KVM 2048 MiB/1 vCPU, OVS `s1`, golden `victim-golden.qcow2`. Không có Mininet/controller:
manager được gọi qua HTTP giống controller.

```bash
docker exec rcd-lab python3 /work/lab/pilot_pipeline_guards.py --out /work/results/trial/pipeline/kvm_pilot_20261030/run1
```

`run0_zombie_counter/`: lượt đầu, số đếm QEMU **sai** vì QEMU `-daemonize` thành zombie dưới PID 1
của container; ca "kill QEMU" đã kill cả zombie. Status/leftover vẫn đọc được nhưng không dùng số
đếm. Đã sửa bộ đếm (loại trạng thái Z) rồi chạy `run1/`.

| Ca (run1) | Arm gốc | Arm module |
|---|---|---|
| P1: 2 `/clone` cùng op | 500 + 200, 1 VM | 200 + 200, cùng port 20, 1 VM |
| P1: kill QEMU giữa readiness | 504 sau 180 s; **còn port OVS `vm20d` + overlay** | 504 sau 180 s; dọn sạch |
| P1: request hợp lệ kế tiếp | **500** (port OVS cũ còn, manager kẹt) | 200, readiness 6.20 s |
| P2: file đã approve | hash 5/5 khớp trong `/srv/corp` | hash 5/5 khớp |
| P2: file chứa PII gốc | **PII có trong `/srv/corp` của guest** | 422, không spawn QEMU |
| P3: từ shell clone → API manager / SSH victim / dịch vụ victim | mở / mở / mở (đọc được JSON `/instances`) | đóng / đóng / đóng |
| P3: readiness clone | 6.23 s | 6.15 s |

Log `run1/p1_A_original_manager.log` cho thấy nguyên nhân 500 ở arm gốc: request trùng thứ hai lỗi
`qemu-img create` vì overlay `clone20.qcow2` đang bị QEMU thứ nhất dùng; request sau lỗi hỏng ở
`ovs-vsctl add-port s1 vm20d` vì port cũ còn.

Guest không có default route, nên Docker gateway đóng ở cả hai arm; rủi ro P3 thực tế là
mgmt0 (manager, victim). Phát hiện mới: QEMU chết trong lúc readiness vẫn chờ đủ 180 s, vì vòng
probe không kiểm process còn sống. Đây là cải tiến tiếp cho P1 (fail-fast). Bước tiếp: full Exp2
N≥3 cặp với cả ba flag để kiểm hồi quy 125 reply/alert100/cut101/noRST/retrans.
