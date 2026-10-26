# TLS bbr_fq: matched congestion-control trial

Chưa chạy/chưa có kết luận. Một redirect + hai control; CUBIC baseline mới và
BBR treatment chạy cùng phiên, giữ endpointTCP cố định/privateCRIU/OVS+IDS,
H2 một connection16stream/response256KiB, fq maxrate52Mbps frontend, return
chỉ netem150ms. Các kỹ thuật này đều ngoài bài, không đổi threshold KS500IPI.

Nhánh BBR đặt net.ipv4.tcp_congestion_control=bbr **chỉ bốn namespace endpoint**
trước tạo socket, không đổi host default. BBR ước lượng delivery rate/minRTT
để đặt pacing/cwnd; fq cung cấp pacing. CUBIC dùng mặc định hiện hành, baseline
phải kiểm từ runtime nếu host default thay đổi. Lưu before/after từng namespace.
Linux module tcp_bbr của kernel hiện tại, không tự gọi là BBRv3.
Nguồn cơ chế: https://github.com/google/bbr/blob/master/README.md

Giả thuyết kiểm: thay congestion control có giảm burst/KS khác biệt giữa lượt
so CUBIC mà giữ throughput/RTT/retrans và backend chuyển thật không? Trượt
cả control-repeat thì chưa quy KS cho migration. Không đổi minp thành median,
không lọc cửa sổ hay timestamp. Sau chạy báo pmin/pmedian/D, control noise,
throughput và session; chưa đủ tiêu chí thì giữtrial.

Chạy chung hai thư mục để so cặp:
```bash
PYTHONPATH=. python scripts/isolated_trial.py --out results/trial/exp1_tls/bbr_fq_20261026/session -- python scripts/run_bbr_tls_trial_20261026.py
```

## Kết quả / thất bại

Đã chạy1redirect+2control, thao tác thực thi exit0 không đồng nghĩa đạt chức năng.
Alert100, CRIUdump thành công, restore thất bại `Can't bind inet socket:
Address already in use`; migrate.json ok=false, backend_port1. Không handover,
không có số KS/Th/RTT sau chuyển hợp lệ; **giữtrial, không chọn**.
Đây là lỗi bind ở lầnrestore đã quan sát, chưa chứng minh BBR gây lỗi hay
mọi lầnBBR đều thấtbại. Hướng BBRchỉpublic/backendCUBIC và rerun kiểm race
**chưa thực hiện** vì user yêu cầu dừng. Không lấy noRST thành sessionmigrate pass.
