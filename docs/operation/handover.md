# Bàn giao kết phiên — 2026-10-27T15:27:36+07:00

User yêu cầu hoàn tất việc dở, cập nhật tài liệu/Notion và kết phiên.
**Không mở thử nghiệm mới; chỉ tiếp khi user yêu cầu.**
Không còn worker/capture RCD hoặc kernel Kaggle dự án đang chạy. Các container
RCD đã dừng sau cohort; Docker daemon vẫn bật. Không cần thao tác tay lúc kết phiên.

## Đã hoàn tất

- **105 tests PASS / 2.09s**: [log](../../results/logs/operation/session_resume_20261027_1329/tests_final.log).
- [Exp2 quiet/direct](../../results/trial/exp2/quiet_console_resumed_20261027/README.md):
  6 lượt / 3 cặp mới, đủ functional/PCAP gates; readiness giảm 24.75%, peak QEMU RSS
  tăng 10.55%. Payload vẫn blocking. Giữ trial; không ghép cohort qua reboot.
- [H2 timestamp](../../results/trial/exp1_tls/timestamp_ns_20261027/README.md):
  9 lượt; 354/2052 window-pairs đổi verdict giữa native-ns và floor-us trên cùng
  packet. Cả hai đều 0/3 primary KS; giữ trial, không đổi ngưỡng theo p-value.
- [Exp4 loadcurve](../../results/trial/exp4/loadcurve_deadline_20261027/README.md):
  30 lượt đủ chức năng, live DAQ biết mẫu số và dropped=0. Deadline đạt rate sát
  1000/2000pps hơn nhưng CPU/jitter không cải thiện đồng đều. Chỉ controller nằm
  trong cgroup Intel, không tương đương Pi thật. Giữ trial.
- [Exp3 canonical PHONE](../../results/trial/exp3/entity_normalized_repair_20261027/README.md):
  đủ 2×1000×3 model; kernel `anhtruong1909/rcd-canonical-eval-20261027/1` COMPLETE.
  Pull 26 file / 0 thiếu; 20 CSV×1000 exact IDs và audit chất lượng đạt. PHONE
  2000/2000, EMAIL 2245/2245 entity, 0 collision/inconsistency theo khóa khai báo.
  Macro gần entity-v1; Faker vẫn ngang/hơn phần lớn metric. Giữ trial; 900 ID ngoài
  prompt pilot không phải validation mới cho rule đã được full-corpus audit gợi ý.
- [MQTT interval audit](../../results/trial/exp1_tls/mqtt_interval_decomposition_20261027/README.md):
  45 lượt đều không đủ điều kiện vì socket write không tương ứng từng frame.
  Chưa có attribution scheduler/kernel/path; giữ negative finding và lý do.
- Các cohort MQTT deadline 27 lượt và H2 headroom 36 lượt trước đó đã summary;
  README, kết quả, kỹ thuật ngoài bài và bài học đã cập nhật. Không chọn official mới.

## Notion / đề xuất pipeline

[Trang đích](https://app.notion.com/p/406730cee68d80109b6bc472f5400e65): **83 trial/audit/
đối chứng + 3 đề xuất**, chia nhóm giữ/thay đổi pipeline. **89/89 page readback đạt**
(gồm trang mẹ và 2 nhóm); mỗi trial có ZIP hồ sơ và chỉ mục raw.
[Hồ sơ xuất bản](notion-publication-20261027/README.md) giữ page ID/URL, SHA và verification;
đọc manifest trước mọi lần cập nhật để tránh tạo trùng.

RCD gốc và CaMeL có PDF native đính kèm; nguồn khác có DOI/link PDF primary.
[Manifest tham khảo](../paper/references/manifest.json) ghi nguồn/quyền/SHA của 4 PDF
local. ZIP scan 6205 file không khớp secret đã biết từ `.env`.

[Ba module mới](../analysis/pipeline-safety-references-20261027.md): P1 atomic reservation/
admission/idempotency; P2 artifact gate theo manifest; P3 management/egress containment.
**Chỉ đề xuất và kế hoạch, N=0, chưa code/test** theo yêu cầu user. Nguy cơ đọc từ
source chưa là exploit đã kiểm chứng. Threat model, baseline/ablation, fault scenarios,
safety/availability/efficiency metrics và references đã ghi đủ.

## Git / dữ liệu

Source/evidence/docs đã tách 6 commit theo chủ đề và push private tới `aec16fe`;
remote `main` khớp HEAD khi kiểm. [Receipt kết phiên](session-close-20261027.json)
ghi timestamp, kiểm process/container, test và nguồn bằng chứng. Commit bàn giao
cuối nằm sau mốc này trong `git log`; kiểm `HEAD`/`origin/main` khi tiếp phiên.
`.agents/`, `.claude/`, mọi AGENTS/CLAUDE/CONTEXT vẫn local và ignored; không đưa
`.env` hoặc credentials thật lên Git/Notion. Source, docs và kết quả gọn được version.
Raw PCAP/VM/checkpoint mới vẫn local/ignored; **chưa có Release backup mới** cho raw
phiên này. Reference PDF local tái tạo từ manifest; attachment đã có trên Notion.
Giữ mọi partial/cache/runtime. Không tác động job hoặc Git của Mobihet khi kết phiên.

## Việc còn mở — chỉ thực hiện khi user tiếp phiên

1. Đọc bàn giao, decisions và lessons; kiểm process/Docker thật theo
   [restart](restart.md), không tự khởi queue cũ. Dùng manifest để sửa page Notion hiện có.
2. KS chưa đạt quy ước rebuild; tác giả chưa đặc tả đủ hai mẫu. Giữ primary 500 IPI /
   mọi p>0.10; không chọn sampling hoặc timestamp resolution chỉ để được điểm đẹp.
3. Muốn attribution MQTT cần byte-offset mapping cả CONNECT/PING/PUBLISH, TCP sequence
   ranges và coverage 20s; kiểm eligibility trước phân rã. Chưa triển khai.
4. P1/P2/P3 chỉ được mở triển khai/test khi user yêu cầu; theo kế hoạch, giữ baseline,
   ablations và các tiêu chí an toàn/khả dụng/hiệu quả cùng metric gốc.
5. Campaign 100 lượt/cấu hình chưa hoàn tất; không suy pilot 3 cặp thành campaign đủ.
   Chưa có Pi thật; không quy đổi cgroup Intel thành GHz ARM. Chỉ promote khi đủ
   bằng chứng và đối chứng; giữ lỗi vận hành riêng ở [incidents](incidents.md).
