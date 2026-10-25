# Checkpoint 2026-10-26 04:07 UTC+7 — đang hoàn tất phiên

**Yêu cầu hiện hành:** hoàn tất task đang dở, tổng hợp docs/bài học rồi dừng;
không mở nhánh thử mới. Máy dự kiến tắt **khoảng 06:46 UTC+7**. User vừa yêu cầu
checkpoint khi context window đạt 50%; đã thêm cùng quy tắc vào **AGENTS.md và
CLAUDE.md local**, CONTEXT local có thứ tự đọc/liên kết. Ba file vẫn ignored.

Điểm vào có version: [README docs](../README.md). Trước tiếp việc đọc
[bài học](../lessons-learned.md), [quyết định](../decisions.md),
[kết quả](../results.md), [bản đồ trial](../results-trial.md).

## Chỉ còn Exp3 full và khóa phiên

Bốn kernel full ban đầu COMPLETE/pull exit 0. **Llama đủ 2 × 1000**, mọi finish=stop.
**gpt-oss chưa đủ:** run 1 đủ 1000, run 2 chỉ 599. Ngân sách 75 phút thiếu cửa sổ
request drain 15 phút, dừng nhận việc phút 60; source build ~31–33 phút, full
26.66/28.74 docs/min. `RESULT left=201/200`, errors=0. Không chấm subset như full.
`process_initial_failed.log` giữ lần kiểm coverage thất bại. Đã sửa công thức budget mặc định,
regression test, commit **9175d23**; kỹ thuật sinh/xử lý và ngưỡng metric không đổi.

**Hai kernel chạy bù đã push 03:48 UTC+7**, account `minhtran0601` (quota trước
launch 27.946 h, reserved 0; hai kernel cũ đã hoàn tất):

- `minhtran0601/rcd-exp3-gptoss-s0-fields-resume1`: đúng 201 ID thiếu run 2.
- `minhtran0601/rcd-exp3-gptoss-s1-fields-resume1`: đúng 200 ID thiếu run 2.

Mỗi kernel 2×T4, cùng model/GGUF/prompt/seed/SLOTS/precision; guard **70 phút**
gồm setup + work×1.3 + drain 15 phút. Prompt missing so khớp JSON với bundle gốc.
Watcher local chỉ theo dõi hai kernel này, tự pull; log
`results/trial/exp3/fields_full_20261026/resume1/watch.log`. Lần kiểm gần nhất cả hai vẫn RUNNING.
  Lệnh tái dựng có hash guard tại `resume1/{README.md,rebuild.py}`. Không có API generator,
network workload hoặc container RCD chạy. Không tác động session dự án khác.

Manifest/expected IDs/code commit/push logs:
`results/trial/exp3/fields_full_20261026/{experiment.json,resume1/manifest.json}`.
Log kernel đầu đã copy `generation_logs/`, không ghi đè/xóa 1599 output gpt-oss cũ.
Core `processing.py`/`ablation.py` cố định từ pilot, hash khóa trong experiment;
**không sửa chúng để làm đẹp điểm**.

## Bước tiếp theo, theo thứ tự

1. Đợi watcher pull hai resume kernel, kiểm output run 2 đủ đúng 201/200 ID.
2. Chạy `python scripts/process_fields_full_20261026.py` với Python bên dưới.
   Script mới chấp nhận planned IDs từng source ban đầu/resume, kiểm union đủ
   1000/run và giao rỗng rồi import. Sinh fields-sentence-style, Faker cùng
   renderer/style control và copy faithful nguyên byte để chấm cùng runtime.
3. Dataset/scorer build tại `kaggle/build/eval-fields-full-20261026/`, owner
   **accanniez**, slug `rcd-fields-full-sentence-style-eval`, dataset
   `rcd-fields-full-sentence-style-data`. Kiểm quota/slot, create dataset, chờ ready,
   push kernel guard45 phút, ledger ngay lúc push, watcher/pull/import đầy đủ.
   Chấm **2 run × 5 file**, require1000: hai hybrid, hai faithful, Faker-style.
4. Chạy `python scripts/summarize_fields_full_20261026.py`: kiểm mọi ID/metric,
   báo 1000 và 900 ID ngoài pilot, paired delta, tỉ lệ field model/fallback.
   Faker deterministic lặp hai file **không phải hai replicate độc lập**.
   Chỉ promote phương án đủ/chất lượng tốt, cohort riêng; baseline v2 giữ nguyên.
5. Cập nhật README trial/official, docs/results/lessons/ledger/session-log;
   tests/secret/ignore/hash/link checks. Commit tách việc và push main; viết bàn giao
   cuối mô tả mọi process/kernel đã kết thúc, không để watcher/GPU còn treo rồi dừng.

## Đã hoàn tất, không chạy lại

- **Gemini baseline:** 2×1000 đã sinh/chấm/import/Fig6. Run1 giữ 1001 dòng có lỗi cũ,
  scorer dedup thành công; số đo tại results.md. Không sinh lại.
- **Exp2:** chọn mask chờ ISO + repack sau 3 cặp full native; root official
  `results/official/exp2/no_honeydata_wait/`. Cold boot/CoW/2048MiB/1vCPU/hai probe/
  blocking giữ nguyên. Control repack-only đã xong. Base image351MiB→~1.1GiB;
  số liệu/giới hạn tại results.md. Không gộp 6 lượt WSL cũ; campaign100 chưa resume.
- **TLS:** mọi scouting/CPU affinity đã phân tích. Th tốt nhất49.733Mbit/s ΔTh0%,
  strict KS còn trượt cả control–control, **không promote**. Bảng/provenance:
  `results/trial/exp1_tls/comparison_20261026/`. PCAP8/8 proxy chứng minh backend
  chuyển; FQ/CPU không chọn, MQTT một lượt pass chưa đủ N. Không đổi ngưỡng.
- Exp3 wrappers/residue/fields pilot/repaired/style đều đã chấm; lý do chọn/loại,
  thành công/thất bại và phòng tránh tại lessons-learned.md, không chỉ trong chat.
- Cache `~/rcd-backup-20261024` xóa theo phép user, giải phóng13.29GiB. Restore32file
  đã kiểm hash, Release private còn46asset; audit ở trial proxy. Không cần cache nữa.

## Runtime / Git / kiểm tra

Repo `/home/odixe/project/reactive-cyber-deception`; Python
`/home/odixe/Tools/miniconda3/envs/rcd/bin/python`, thêm env bin vào PATH cho watcher.
Native kernel7.0.0-38-generic, clocksource `tsc`, đo không nhảy giờ. **Không áp
workaround WSL/Hyper-V/NTP cũ**. Docker daemon còn, toàn bộ container RCD đã dừng.
User đã mở Docker/thêm `.env`. Credentials ngoài Git, process-scoped Kaggle helper.

Đã push đến **ef65093**: ignore/untrack agent, processing/sharding, TLS, Exp2,
Gemini/pilot, host setup/token-only, full workflow, docs/bài học. Budget fix9175d23
và checkpoint/resume đã push đến **f163682**; chỉ audit/checkpoint mới hơn còn chờ commit. Setup thay đổi có sẵn trước phiên đã review/
test, lưu riêng e331bb7, không gộp vào kết luận tối ưu. Không co-author.

Trước budget fix:65 test pass, py_compile/bash syntax/secret/ignore/link checks đạt;
69 file Exp2 promoted khớp SHA nguồn. Budget regression và toàn bộ **66 test đã đạt** sau sửa. Kiểm lại toàn
bộ sau thay đổi cuối. Hiện **không cần thao tác tay**; chưa có lý do dừng kernel tay.
