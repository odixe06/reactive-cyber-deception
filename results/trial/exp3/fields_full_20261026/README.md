# Exp3: mở rộng fields + sentence style, 2 × 1000/model

Phương án từ [pilot](../fields_sentence_style_20261026/README.md), **chưa promote**
trước khi đủ/chấm toàn bộ corpus. Giữ 1000 `doc_id` v2, 2 seed/run mỗi model,
temperature 0.7/top_p 0.95/max_tokens 4096; Llama-3 fp16 vLLM TP2, gpt-oss native
MXFP4 llama.cpp 2 server. Không đổi model precision hoặc metric.

## Kỹ thuật ngoài bài, giữ nguyên từ pilot

- Prompt JSON giá trị + metadata kiểu/độ dài/số dòng, template sanitized đầy đủ.
- Parser object/key normalization, renderer template, typed Faker fallback cho
  trường không hợp lệ; đếm tỉ lệ trường thật sự do model tạo, lỗi nguồn và fallback.
- Nếu trường gốc không có kết câu, bỏ `[.!?]` đứng trước whitespace/cuối giá trị
  giả; giữ tên/chữ/số/thân, không đổi splitter/encoder/công thức FC/CC/SS.
- Có **Faker + cùng renderer/sentence style** làm control, để không quy mọi tăng
  format/CC cho model. Raw và baseline faithful 2 × 1000 vẫn giữ riêng.
- Output faithful cũ được copy nguyên byte và **chấm lại cùng runtime/encoder**
  với output mới, không sinh lại baseline. Hash nguồn được lưu; cùng 1000 ID/run.

Pilot tăng CC chủ yếu nhờ giữ căn câu: đây là LLM + phần mềm định dạng, không phải
điểm LLM thuần của bài. FC/CC cao hơn bài là chất lượng đo được, không ép giảm để
khớp con số. SS và khả năng thay PII/residue phải được báo cùng điểm.

## Thiết kế / provenance

Mỗi model tách 2 kernel: ID chẵn/lẻ, mỗi kernel sinh cả run 1/2. Union phải đủ
1000 ID/run, giao rỗng; không lọc theo metric. Guard từ tốc độ pilot đo được:
Llama ~21 tài liệu/phút, setup + work×1.3 → 80 phút; gpt-oss 32.85 tài liệu/phút,
source build ~27 phút → 75 phút. Mỗi account chỉ 2 GPU session.

100 ID đầu đã dùng thiết kế trên pilot, nên báo thêm kết quả **900 ID còn lại**
như kiểm tra ngoài tập thiết kế; bảng 1000 vẫn giữ để đúng kích thước bài. Không
thay đổi quy tắc sau khi xem điểm 900 mẫu và không chỉ báo các tài liệu đẹp.

Source code ở commit `a797d70`, input/code SHA và kernel ledger trong
`experiment.json` và [kaggle-runs.md](../../../../docs/operation/kaggle-runs.md).
Raw import tại `raw/run{1,2}/generations/`, output xử lý/chấm tại `run{1,2}/`.
Chỉ chọn official khi đủ 2 × 1000/model và kiểm toàn bộ output, không dùng pilot
100 mẫu thay thế kết quả chính thức.


## Sự cố coverage và chạy bù

Bốn kernel đầu đều COMPLETE và pull exit 0, nhưng gpt-oss chỉ sinh 799/800 trên
1000 job/kernel: run 1 đủ 500/shard, run 2 chỉ 299/300. `RESULT left=201/200`,
errors=0; guard 75 phút dừng nhận request từ phút 60 do drain 900 s. Budget ban đầu
quên cộng cửa sổ drain; tốc độ full 26.66/28.74 docs/min cũng thấp hơn pilot 32.85.
Không coi status COMPLETE là đủ và không chấm subset thiếu như full.

Giữ nguyên 1599 output gpt-oss đã sinh. Chạy bù **đúng 401 ID run 2**, hai shard
201/200 trên `minhtran0601`, prompt so khớp từng JSON với bundle ban đầu, cùng
model/GGUF/seed/params/SLOTS, chỉ tăng ngân sách có tính drain. Mỗi kernel guard
70 phút = đủ setup + work × 1.3 + drain 15 phút. Không xem output metric để chọn ID.
Chi tiết tại `resume1/manifest.json`; mỗi source có expected IDs, union cuối phải
đủ 1000/run, giao rỗng. Log ban đầu trong `generation_logs/`, lỗi validation đầu
trong `process_initial_failed.log`, không xóa hoặc che sự cố. Kết luận chỉ sau khi ghép đủ/chấm đủ.
