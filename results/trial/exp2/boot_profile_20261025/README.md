# Exp2: phân rã boot trên host Linux native

Chẩn đoán, **không phải full Exp2**, chưa dùng thay số chính thức. Không attacker,
không Snort/controller redirect. VM vẫn KVM 2048 MiB, 1 vCPU; qcow2 overlay và probe
hai dịch vụ :11111/:22 giống clone manager chính thức.

Lượt diagnostic chạy khi Gemini/tải backup còn hoạt động: KPI#2 **6.288 s**, boot
6.189 s. `systemd-analyze`: kernel 1.534 s + userspace 3.687 s; riêng
`rcd-honeydata.service` **2.040 s**, wait-online 20 ms. Bằng chứng:
`diagnostic/boot_r1.{json,diagnostic.txt,console.log}`.

Ngoài bài: Debian/cloud-init/systemd, dịch vụ probe và cơ chế honeydata ISO do rebuild
tự chọn. Bài không công bố guest image/boot chain. Loại bước đợi ISO của Exp3 khỏi
Exp2 không LLM có cơ sở; không được giảm định nghĩa readiness để làm đẹp KPI.

```bash
docker exec rcd-lab python3 /work/lab/exp2_boot_bench.py --reps 3 --out /work/results/trial/exp2/boot_profile_20261025/isolated
```

Các lượt nhận kết quả so sánh phải chạy khi host không có job nặng, ghi CPU và
probe đồng hồ. So cùng host native, không lấy chênh WSL→native làm tác dụng tối ưu.
