# Exp3: constrained JSON decoding, pilot ngoài tập pilot cũ

Đã push hai kernel `khanhmay0304/rcd-constrained-{llama,qwen}-20261026`;
trạng thái xem `watch.log`, manifest và ledger. Mỗimodel2×100, **không phải full**.
100 ID chọn cố định seed20261026 từ900ID ngoài tập pilot thiết kế cũ; dùng cùng
ID/seed/prompt với unconstrained counterpart trong full corpus.

**Kỹ thuật thêm ngoài bài:** vLLM StructuredOutputsParams(json=schema) giới hạn
token hợp lệ để output có đủ đúng keyplaceholder, không keythừa, giá trịstring
khôngrỗng. JSONgrammar áp trong decoding, không đợi modeloutput sai rồi chỉ
repair. Schema không chứaPII nguyên bản. Prompt không đổi; renderer/parser/
typedfallback/sentence-style theo hashpipeline cũ. JSONschema **không bảo đảm**
đúngkiểuđịa chỉ/email/card hoặc quan hệbusiness; phải đo riêng, không suy từJSONvalid.
NguồnAPI: https://docs.vllm.ai/en/latest/features/structured_outputs/

Qwen là model thêm ngoài bài; Llama là model paper. fp16/vLLMTP2/2×T4,
params.7/.95/4096, seedrun*100000+docnumber, chunk25 để progress đủthường.
Guard35phút, stall20phút, tựkết thúc; budget bảo thủ cho200fieldsinferences,
chưa đo overheadcompilegrammar nên phải báo lại sauchạy.

`build.py` tái dựng đúngID/schema và worker modification cục bộ; không sửa gen
baseline hay processing/ablation đang chạyfull. `experiment.json` giữID/hash/
param/job, `launch.py` chỉpush từngjob mộtlần, ledger ngay saupush; quota trước
launch29.089h/reserved0, tốiđa2slot cùngaccount. Watcher local được pause khi đo
mạng, cloud vẫn chạy. Không overwrite rawfull/tuneprompt sau xemđiểm.

Sau pull exit0: kiểm100ID/run, finish/errors/schema_valid, field model/fallback,
residue/leak/typevalidity/diversity và generationlatency. Chấm pairedCC/FC/SS
cùngencoder/runtime với unconstrained100ID, giữmọiID kểcảfailure. Không dùng
pilot thay1000doc hoặc promote trước full/holdout. Nếu không cải thiện hay
chỉschema tốt hơn mà macro/diversity giảm, ghi rõ và giữtrial.

## Kết quả / quyết định khi dừng

Hai kernel COMPLETE, pull exit0, đúng100ID/run/model, đã import/render.
Paired cùng100ID, fractionfieldmodel trước→sau:
Llama run1 .86567→.87045, run2 .86806→.88000;
Qwen run1 .94925→.87164, run2 .94687→.87224.
Llama strict lỗi3/1doc; Qwen2/1doc. JSONparse Llama99/100 và100/100,
Qwen99/100 mỗi run. **3/400 output JSON không hoàn tất đều finish=length**;
grammar không bảo đảm object hoàn chỉnh khi chạm max_tokens. Strict còn từ
trùng value hoặc overlapgiá trịgốc, những điều schema chưa ràng buộc.

**Giữtrial, chưa chọn**: giảm sai cú pháp/key nhưng không chứng minh cải thiện
macro; Qwen còn giảm tỷ lệ fieldmodel ~7.5điểm%. Chunk25 khác fullQwen50,
fullLlama100; seedgiữ nhưng batchingkhác là hạn chế khi quy mọi thayđổi value
cho schema. JSONschema không thay validatornghĩa/quan hệ/đa dạng.
CHƯA chấmFC/CC/SS; khônglaunchscorer vì user yêu cầu dừng. Paired/schemaaudit
ở paired_schema_audit.json. Không dùng pilot thay full1000.
