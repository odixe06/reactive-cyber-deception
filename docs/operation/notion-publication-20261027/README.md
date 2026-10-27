# Báo cáo Notion và hồ sơ bàn giao

Đích người dùng: [Phương pháp cải tiến đồ án](https://app.notion.com/p/406730cee68d80109b6bc472f5400e65).
Phạm vi đã chốt: toàn bộ phương án cải tiến; hồ sơ gọn và chỉ mục raw, không tải
PCAP/VM/checkpoint lớn lên Notion. Không đưa `.env` hoặc credentials thật.

## Nội dung đã xuất bản

- [Giữ pipeline trong phép so](https://app.notion.com/p/406730cee68d8117be11f6e16c47e2c8):66page.
- [Thay đổi pipeline](https://app.notion.com/p/406730cee68d81c2962ae1e95685727b):20trial và3đềxuất/kếhoạch.
- Tổng86trial/audit/đối chứng, mỗi page có ZIP hồ sơ và `RAW_AND_FILES_INDEX.csv`.
  Các biến thể cùng PCAP không được tính thành network replicates mới.
- Ba đề xuất mới về admission/idempotency, artifact gate và management/egress
  containment có threat model, baseline/ablation, fault scenarios, metrics và
  references; **N=0, chưa code hoặc thực nghiệm** theo yêu cầu kết phiên.
- PDF native: RCD gốc do người dùng cung cấp và CaMeL CC BY4.0; CaMeL còn được
  đính kèm ở đề xuất artifactgate. Các nguồn khác có DOI/linkPDFprimary.
  [Nguồn, quyền, checksum của4PDF tải local](../../paper/references/manifest.json).

## Kiểm chứng

[Manifest](manifest.json) giữ ID/URL/source/bundleSHA/fileuploadID từng page;
không chứa URL upload hoặc headers có thời hạn. [Readback](verification.json)
đã kiểm **92/92page**: trang mẹ,2nhóm,86trial và3đềxuất; title, fileblocks và
số childpages đúng. [Privacy check](privacy-check.json):6.205file trong83ZIP,
không khớp secret đã biết từ `.env`; đây không phải chứng minh không còn mọi
loại thông tin nhạy cảm chưa biết. Source/log/metric đầy đủ trong file đính kèm.

Phân loại theo **delta của trial**; baseline có thể kế thừa relay/CRIU/renderer/
cache ngoài paper, được nói rõ trong mỗi page. Không gọi nhãn “giữ pipeline” là
xác nhận faithful hoàn toàn với bài gốc. Lỗi vận hành không thành lỗi kỹ thuật.

## Tiếp tục cập nhật

Đọc manifest rồi fetch page hiện có; cập nhật theo ID, không tạo trùng. Không
replace cả trang mẹ làm mất childpages. Exporter local:
`PYTHONPATH=. /home/odixe/Tools/miniconda3/envs/rcd/bin/python scripts/build_notion_handover_20261027.py`.
Lệnh chỉ tạo payload/ZIP cache, không tự publish. Không đưa credentials vào cache.
Nguồn PDF tải local là cache tái tạo từ manifest; PDF không có quyền phân phối
đã xác minh được liên kết primary, không rehost tùy tiện trong repo.

## Bổ sung sau phiên kiểm chứng KS

Ba trial mới giữ pipeline: MQTTbyte-offset45lượt cũ, H2calibration18lượt mới/
40872KS vàrequestcap4control mới. [Báo cáo](../../analysis/ks-fresh-confirmation-20261027.md).
ZIPgiữfullks_tests.csv5.1MiB trước nén, không cắtwindowtable. [Privacyfollowup](privacy-followup.json)
kiểm3ZIP mới; receipt6205file ban đầu giữ nguyên, không gọi cácfiletrùng làunique.
Root/group/counts vàlinkordinal→byteoffset đãcậpnhật;3proposal vẫnNOTRUN.
