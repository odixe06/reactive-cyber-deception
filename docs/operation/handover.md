# Bàn giao — OWNER PAUSED, backup trước xóa local

Cập nhật **2026-10-24**. User yêu cầu **dừng phiên**, ghi trạng thái, backup toàn bộ dự án/runtime lên GitHub private trước khi xóa local. **Không tự resume campaign hoặc Gemini**; chờ user yêu cầu rõ ràng.

## Trạng thái đã dừng

- Campaign dừng an toàn **02:15:19 UTC+7**, sau `exp1 seq_sat_r7`, trước `exp4 one_nosat_r7`. Service `rcd-network-campaign-20261024` inactive/dead, kết quả success. `results/campaign.stop` còn để ghi nhận dừng.
- **NTP đã tự bật lại**, `systemd-timesyncd` active. Clocksource lúc dừng `hyperv_clocksource_tsc_page`; mất thiết lập khi reboot. Helper đo cần dừng NTP, đợi 60 s, probe 120 s, rồi giám sát suốt từng lượt; tự bật NTP lại khi dừng/lỗi ([findings](../findings.md), [restart](restart.md)).
- **Mọi container RCD đã dừng**: lab/controller/ids/honeydata. Các process QEMU còn thấy trước khi stop lab chỉ là zombie; không có phép đo sống. Dự án khác ngoài phạm vi backup này giữ nguyên.
- Gemini vẫn dừng theo user. Không có kernel Kaggle dự án nào được khởi động thêm trong phiên này.

## Kết quả và điểm resume

| Thực nghiệm | Hoàn tất lúc dừng | Tiếp khi user yêu cầu |
|---|---|---|
| Exp1 TCP one/two/seq × nosat/sat | **7 lượt/cấu hình**; hai ca `_hscut` đủ 6 | Campaign tự bỏ qua meta đã có; `_hscut` chỉ đến lượt 10 |
| Exp4 | **6 lượt/môi trường** | `one_nosat_r7` là phép đo còn thiếu kế tiếp |
| Exp2 blocking KVM | **6 lượt** | `blocking_r7` |
| Exp1 TLS và control | **6 lượt/giao thức/mỗi nhánh** | lượt 7 ssh/h2/mqtt redirect + control |
| Exp3 v2 | Faker, Llama-3, gpt-oss: sinh/chấm đủ 2 × 1000 | Gemini còn thiếu như bên dưới |

Đích campaign vẫn **100 lượt/cấu hình**. 4 analyzer đã chạy lại tuần tự sau dừng; CSV/figures/bảng snapshot mới ở [results.md](../results.md), log `results/logs/paused_20261024/`. Không chạy analyzer/build/backup song song khi đang đo.

Gemini: run 1 đủ 1000 tài liệu thành công nhưng file có **1001 dòng** (giữ dòng lỗi cũ d0508); phải loại dòng lỗi khi chuẩn bị chấm để không trượt assert 1000. Run 2 **500/1000**; generator chỉ tiếp khi user yêu cầu và quota cho phép. Credential/API key user tự giữ trong `.env`; sau đủ 2 × 1000 mới chấm/import, cập nhật Fig. 6 và ledger [kaggle-runs.md](kaggle-runs.md).

5 lượt CPU cao đã thay và audit (97 file gốc khớp SHA-256), không chạy lại lần nữa: Exp4 `one_nosat_r2`, `one_sat_r2`; Exp1 `seq_sat_r2`; TLS `mqtt_r3`; TLS control `h2_r3`. Bản cũ ở `results/trial/<exp>/host_load_20261024/`; số liệu và giới hạn kết luận ở [results.md](../results.md). `two_nosat_r6` từng bị ngắt lúc checkpoint Git đã chạy lại xong; bản bị ngắt giữ ở `results/trial/exp1/interrupted_for_git_20261024/`.

## Backup và khôi phục

- **Phạm vi user đã duyệt**: toàn bộ `/home/odixe/reactive_cyber_deception`, cả log/PCAP/raw/VM, agent instructions/skills/helpers từng local-only; runtime conda `rcd`, 5 Docker images dự án, filesystem 4 container RCD, volume `rcd_snortsock`, cache BERT/MiniLM. Khóa SSH/TLS lab và VM/checkpoint chứa chúng **được phép** backup private.
- **Loại `.env` và real API/account credentials**; user tự lưu. Không backup credential global GitHub/Kaggle/HF; đăng nhập lại trên máy mới nếu cần.
- GitHub: `odixe06/reactive-cyber-deception` (private). Dữ liệu lớn ở Release **`backup-2026-10-24`**; source, tài liệu, log nhỏ ở Git.
- Hướng dẫn tải, checksum, pull/build/runtime/resume: [backup-20261024/RESTORE.md](backup-20261024/RESTORE.md). Kết quả tải-ngược/restore thử và asset index sẽ nằm cạnh tài liệu này trong `VERIFIED.json` / `ASSETS.json`, cũng được đính vào Release. Chỉ coi backup hoàn tất khi VERIFIED báo verified.
- Checkpoint trước backup: `e802ee1` cùng `18dac39`, `dea28f3` đã push và xác minh remote; checkpoint backup mới xem lịch sử Git và VERIFIED. Dữ liệu PCAP/VM không nằm trong Git nhỏ, phải tải Release để khôi phục đầy đủ.

## Phiên sau

1. Clone/pull repo, đọc tài liệu restore và VERIFIED; tải đủ asset, kiểm SHA-256, khôi phục project/runtime. User đặt lại `.env`/credential riêng.
2. Chạy test, kiểm Docker/KVM/clocksource. Không mặc định máy mới đã tương đương chỉ vì đã load image.
3. **Chờ user cho resume**. Khi được yêu cầu: chạy helper campaign ở restart; nó tiếp cấu hình thiếu của lượt 7 và giữ đích 100. Gemini là công việc riêng, vẫn cần user yêu cầu.
4. Sau khi dừng lần tiếp theo: phân tích tuần tự, ghi N/SD/tỉ lệ đạt, cập nhật bàn giao/nhật ký, commit/push theo việc.

Vấn đề mở: throughput/KS TLS vẫn có lượt trượt; bão hòa có ΔRTT lớn; Exp4 là cgroup giả lập chứ chưa phải Pi thật; model thay thế và VM migration là các lệch đã ghi trong fidelity audit. Không thay ngưỡng để làm đẹp kết quả.
