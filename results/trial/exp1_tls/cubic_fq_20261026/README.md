# TLS cubic_fq: matched congestion-control trial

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

## Kết quả

Đã chạy1redirect+2control. Redirect/session tiếp tục; Th49.734→49.724Mbps
(−0.0198%), ΔRTT−0.023ms, retrans/RST0; KSmin3.915e−135,
171windows. **Không đạt KS, giữtrial.** Congestioncontrol thực ghi JSON từng
namespace; microsecond-PCAP IPI dùng integer ticks. Không quy KS cho migration
khi control noise còn chưa định lượng đủ.
