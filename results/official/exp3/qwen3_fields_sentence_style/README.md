# Qwen3-8B — cohort cải tiến bổ sung, 2×1000

Chọn Qwenhybrid từ [trial đầy đủ](../../../trial/exp3/qwen3_full_20261026/README.md).
Qwen là model ngoài paper; không có số Qwen trong Fig.6 để gọi tái lập cùngmodel.
Faithful và năm control chấm cùng runtime giữ cạnh hybrid để audit, không chọn
faithful làm giải pháp đạtpaper vì FCthấp/residuecao. Baselinev2 và cohort
Llama/gpt trước giữ riêng. Mọi1000ID/run retained, kiểm thêm900ID ngoài pilot.

Kỹ thuật ngoài bài: promptJSONfields, parserrepair, exacttemplate renderer,
typedFakerfallback và sentence-style đã khóa từ pilot cũ; không thay metric,
splitter hay encoder. Tỷ lệ model94.38/94.26%, còn lại fallback; không gọi LLMthuần.

TB hai run: hybridFC0.986380/CC0.945884/SS_doc0.925162,0residue/overlap;
faithful0.733350/0.914873/0.942107,845/862doc cònplaceholder. SSgiảm0.016945,
không che tradeoff. Faker-style0.990568/0.950698/0.929181 ngang/hơn; chưa có
ưu thế LLM. PHONEunique chỉ9.55/9.25% trên2000field/run; macro không chứng
minh đa dạng/nghĩa/đánh lừa attacker. Nguồn/hash/coverage/paired và fieldaudit đi kèm.

Chọn làm cohortQwenhybrid chính để so sánh pipeline, không chọn constrainedJSONpilot.
Generation, rawlogs và mọi lỗi/schema/fallback giữ tại trial; promotionhash kiểm
tất cả file đã copy. Fakerfilelặp là một control deterministic, không hai replicate.
