# Bàn giao đang thực hiện — 2026-10-26, Linux native

User 26/10 yêu cầu hoàn tất việc đang dở rồi **dừng phiên**, không mở thêm nhánh thử. **Gemini đã hoàn tất**. Ngữ cảnh tập trung tại [README docs](../README.md), bài học bắt buộc đọc ở [lessons-learned.md](../lessons-learned.md); CONTEXT local chỉ trỏ đường. Campaign 100 lượt Exp1/Exp4 chưa resume; ưu tiên trial. Mỗi kỹ thuật mới có folder riêng dưới `results/trial/`, README công khai phần ngoài bài; chỉ chọn official sau số đo hợp lệ.

## Host và Git

- Repo `/home/odixe/project/reactive-cyber-deception`; Python `/home/odixe/Tools/miniconda3/envs/rcd/bin/python`. Native kernel `7.0.0-38-generic`, clocksource `tsc`; probe và monitor các lô không nhảy giờ. **Không áp workaround WSL/NTP cũ.** User đã mở Docker và thêm `.env`.
- Đã push: `587458d` ignore/untrack agent, `a797d70` processing/sharding, `7ed4558` TLS, `2096648` Exp2, `89f0ddf` Gemini/pilot. Source full workflow `1f98ef3` và setup `e331bb7` đã commit; push cùng tổng hợp docs/kết quả cuối, không co-author.
- Thay đổi setup/native/token-only có sẵn trước phiên đã review/test và lưu riêng trong `e331bb7`; không gộp vào kết luận tối ưu, không đổi global Kaggle login.
- User đã cho xóa cache download. `/home/odixe/rcd-backup-20261024` đã xóa, giải phóng 13.29 GiB; Release backup-2026-10-24 còn 46 asset. Đã verify đủ 27 part trước xóa; restore chọn VM/key/PCAP, 32 file khớp manifest. Audit trong trial proxy: `restore_verified.json`, `backup_cache_cleanup.json`. Không restore toàn bộ archive lên checkout đang sửa.

## Đã xong

- **Gemini baseline:** 2 × 1000 ID thành công, đủ chấm/import và cập nhật `results/official/exp3/v2/fig6.png`. Run 1 giữ nguyên 1001 dòng gồm lỗi cũ; builder dedup successful ID, không xóa raw. Số đo chính ở [results.md](../results.md). Log resume gồm các khoảng chủ động pause khi đo mạng, không dùng làm benchmark API latency.
- **Exp2:** 3 cặp full native, chọn `victim-no-honeydata.qcow2`; cả 3 lượt tối ưu đã promote đủ vào `results/official/exp2/no_honeydata_wait/` với hash/provenance. Runner/campaign/analyzer dùng root mới, không trộn N=6 WSL cũ. Đích vẫn 100, hiện N=3. Boot vẫn cold guest boot/CoW/2048 MiB/1 vCPU/readiness hai port/blocking. Image sửa offline qua raw và repack; footprint ~1.1 GiB so 351 MiB gốc: không quy toàn bộ tác dụng cho mask unit nếu chưa tách repack.
- **Exp3 processing:** wrappers/residue đủ 2 × 1000/model Llama/gpt-oss, không chọn; CC không lên. Fields-json pilot 2 × 100/model đã sinh/import, parser strict Llama lỗi vì prose/keys, raw vẫn giữ. Fields-repaired + typed Faker fallback chấm paired đủ 100: FC tăng, CC giảm. Đã tìm dấu chấm trong trường giả làm lệch sentence-index: best-match ~0.98, index ~0.76; trial `fields_sentence_style_20261026` thêm canonicalization cố định, không sửa metric.
- **TLS:** đã đo proxy/reactive, 4 stream + duplex shaping, OVS forwarding 4/16 stream, VM native control, MQTT compatibility, FQ pacing, CPU affinity. OVS 16 stream đạt ~49.733 Mbit/s và ΔTh ~0, nhưng KS min vẫn trượt ở cả control–control; **chưa promote TLS**. FQ trượt cả throughput; CPU affinity trượt cả ΔRTT. Tổng hợp tại `results/trial/exp1_tls/comparison_20261026/`.
- MQTT native: AppArmor chặn config `/dev/shm`, rồi chặn socket UNIX parasite CRIU. Lượt lỗi giữ riêng và có reason; trial `tcp_proxy_mqtt_compat_20261025` dùng broker copy riêng cùng binary trong lab, profile container unconfined, không sửa policy host. Cũng sửa helper chỉ waitpid sau dump thành công. Phiên MQTT compat chuyển thành công, chưa đủ N để chọn chính.

## Trạng thái lúc cập nhật

- Lô TLS đã dừng, không còn workload mạng sống; runner dừng controller/ids. Lab đã dừng bằng `docker compose stop lab`; không còn container dự án chạy.
- **3 cặp boot-only repacked-unmasked vs optimized đã xong**, kết quả/provenance tại `results/trial/exp2/repack_control_20261026/README.md`.
- Pilot sentence-style đã COMPLETE/pull/import, 2 × 100/model; CC ~0.95, FC ~0.987. **4 kernel full đang RUNNING** từ 00:53 UTC+7: `odixe0502/rcd-exp3-selfhosted-s{0,1}-fields` (guard 80 phút), `minhtran0601/rcd-exp3-gptoss-s{0,1}-fields` (75 phút). Chỉ 2 session/account, quota kiểm trước push. Raw/manifest: `results/trial/exp3/fields_full_20261026/`; source snapshot `a797d70`.
- Watcher `scripts/kaggle_watch.py` theo dõi đúng 4 kernel và tự pull; log `results/trial/exp3/fields_full_20261026/watch.log`. Watcher được resume sau phép đo CPU, không còn API generator. Xem [kaggle-runs.md](kaggle-runs.md).

## Tiếp theo — tiêu chí hoàn tất

1. Đợi watcher pull đủ 4 shard full. Chạy `python scripts/process_fields_full_20261026.py`: kiểm hash code/corpus, coverage toàn bộ 1000 ID/run, xử lý theo quy tắc pilot cố định và thêm Faker cùng renderer/sentence-style control. **Không sửa processing.py/ablation.py trong khi lô full đang chạy.**
2. Upload dataset/build scoring kernel từ `kaggle/build/eval-fields-full-20261026/` qua account `accanniez`, sau khi kiểm quota/slot; guard 45 phút. Ghi ledger, đợi xong, pull/import đủ metrics/summary. So baseline faithful và báo riêng 900 ID ngoài tập thiết kế pilot. Chỉ promote nếu đủ 2 × 1000 và kết quả hợp lệ; Gemini faithful giữ nguyên cohort riêng.
3. Phân tích CPU affinity/README/bảng TLS đã xong. Giữ mọi KS p>0.10 trên từng 500 IPI; không bỏ cửa sổ trượt/đổi threshold. TLS chưa tái lập đầy đủ; code tác giả công khai không có benchmark/PCAP Table 2. Không mở thêm nhánh trong phiên đóng này.
4. Cập nhật README từng trial, `docs/results-trial.md`, findings/deviations/fidelity, kết quả, ledger. Gemini đã đủ baseline; không chạy lại.
5. Tests toàn bộ, py_compile/bash syntax, git diff/secret/tracking checks; commit tách tooling/TLS/Exp2/Exp3/docs, push. 65 test đã đạt, source syntax/ignore/secret/69 hash Exp2 đã kiểm; chạy lại khi source/kết quả mới cần kiểm.
6. Viết lại bàn giao/nhật ký cuối phiên và trạng thái process/kernel thực tế.

Công cụ đo cô lập: `scripts/isolated_trial.py` không đổi NTP; tạm SIGSTOP generator cùng checkout và tự resume trên exit/signal. Không build/analyze/hash lớn trong phép đo. Lệnh rerun, kỹ thuật ngoài bài và raw CSV nằm trong README từng trial. Hiện **không cần việc tay**.
