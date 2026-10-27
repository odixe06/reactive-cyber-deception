# Exp3: entity registry với khóa PHONE chuẩn hóa

## Vấn đề đã tái hiện / dự đoán trước chạy

[Entity v1](../entity_repair_20261027/README.md) đủ2×1000×3model; PHONEsurface
unique2000/2000 nhưng sau bỏ định dạng chỉ1921–1992/2000, còn8–44nhóm collision.
Lookup/reserve so chuỗi casefold nên cùng số khác dấu tránh được kiểm va chạm.
Regression tối thiểu: hai sourceentities khác nhau sinh `415-555-1234` và
`(415) 555-1234`; registry phải thay giá trị thứ hai, không đổi giá trị entity đầu.

Giả thuyết1: collision do surfacekeys; canonicalkeys sẽ đưa normalizedcollision
về0 trên cùng corpus. Giả thuyết2: candidateFaker lại va chạm; cũng phải kiểm
canonicalkey trước chấp nhận. Giả thuyết3: đếm nhầm repeat cùng entity; audit phải
phân biệt sourceidentity với outputidentity, giữ extension khác nhau riêng biệt.

## Kỹ thuật ngoài bài / cách hoạt động

Kế thừa typedvalidators và entityregistry v1 từ frozen hybrid. Chỉ thay khóa
PHONE ở cả lookup/candidatevalidation/reserve: tách extension, bỏ mọi non-digit
ở base, ghép extension nguyên digits. EMAIL vẫn strip/casefold như v1. Không đổi
chuỗi hiển thị của field hợp lệ/unique; chỉ collision/invalid mới dùng seededFaker,
sameentity vẫn reuse replacement. Không suy countrycode, không coi số có extension
khác là một entity; sourceidentity giữ quy ước hash type+dot-strippedsource cũ.
Registry theo model/run, thứ tựdoc_id cố định, tối đa100attempt rồi fail rõ.

Không đổi prompt/model/evaluator/corpus hay sửa rawoutputs cũ. Đây là software
repair bổ sung ngoài paper, không gọi LLM thuần. Mỗi model2×1000, matchedhybrid
vàFaker, báo thêm entityv1 nếu dùng so; control cùng runtimeGPU,900ID ngoài pilot.
Registry có state từ100ID đầu, không phải entity-disjointholdout.
Auditpredecessor đãxemfull1000 vàdẫn tới sửa canonical;900ID chỉngoài promptpilot
gốc, làvalidationmôtả, **không phải freshheldout** cho thuậttoán sửa này.

## Điều kiện kiểm / bài học cần chốt

Trước scoring: regression phải bắt formatcollision, sameentityreuse và extension;
fullcoverage/template/no literaloverlap, valid/invalid/unchecked, PHONE/EMAIL
normalizedcollision và sourceinconsistency0. Báo unchanged/Fakerreplacements/
modelretentionbounds, không suy unchangedhybrid là toàn bộrawLLM.
Sau scoring: FC/CC/SS từngrun/full1000/900ID và Fakercontrol; không chọn chỉ vì
diversity tăng hoặc macro vượtpaper. Giữ official cũ đến đủ bằng chứng tradeoff.

## Kết quả generation/quality trước scoring

Đủ2×1000×3model, fulltemplate/coverage và PHONE/EMAIL validator gate đạt.
[quality_audit](quality_audit.json) dùng normalization độc lập code repair;
[processing/provenance](processing_manifest.json), [source hashes](source_manifest.json).
PHONEdistinct2000/2000, EMAILdistinct2245/2245entity ở mọi bộ; cảhai0collision,
0sourceinconsistency. PHONE cóextension giữ riêng, không tự suy countrycode.
CREDIT_CARD cóformatunchecked, các loại khác chưa cóvalidator không gọi valid.

| Model | Run | Field thay/16734 | Faker replacements | Reuse | Model retained lower–upper / tổngfield |
|---|---:|---:|---:|---:|---:|

| llama-3-8b-instruct | 1 | 2229 | 2224 | 5 | 72.51–83.82% |
| gpt-oss-20b | 1 | 2145 | 2140 | 5 | 86.26–87.15% |
| qwen3-8b | 1 | 2956 | 2951 | 5 | 76.71–82.20% |
| llama-3-8b-instruct | 2 | 2261 | 2256 | 5 | 72.53–83.99% |
| gpt-oss-20b | 2 | 2094 | 2089 | 5 | 86.67–87.43% |
| qwen3-8b | 2 | 2912 | 2907 | 5 | 76.86–82.38% |

103tests đạt; [regression RED](../../../../results/logs/operation/session_resume_20261027_1329/canonical_red.log)
bắt chính sốtrùng format, không chỉ thiếu API; [GREEN/fulltests](../../../../results/logs/operation/session_resume_20261027_1329/tests_after.log).
V1surfacekey vẫn làdefault để giữ tái lập; canonical làopt-in của phươngánmới.
Không rerunghiđè outputs/scorer cũ. Bundle private2T4/GUARD45min,2×10files đãbuild,
datasetready/pushv1 thànhcông trênanhtruong1909; [receipt](push_receipt.json).
Macro/paired chưa biết, không chọn official từ quality riêng. Trạngthái theo
[handover](../../../../docs/operation/handover.md) và[ledger](../../../../docs/operation/kaggle-runs.md).

## Bài học

Uniqueness cần định nghĩa trước ở lớp ngữ nghĩa phù hợp và áp cùng khóa trênmọi
lookup/candidate/reserve. Kiểm regression nhỏ **và** toàncorpus để không che
collisiondo định dạng hoặc nhầm repeatedentity là collision. Diversity tăng là
kết quả softwarepostprocessing, không bằng chứng model tự sinh đa dạng hơn.

## Scoring/paired hoàn tất

GPUv1 COMPLETE,pull26file/0missing,20CSV×1000exactIDs/finiteFC,CC,SS,2summary×10model/importđủ. [Pullreceipt](pull_receipt.json), [quality/pairedfull/900](quality_scored_audit.json). Từngrun, khônggộp thành2000modelrep độc lập.

| Model | Run | FC | CC/BERT-index | SS/doc |
|---|---:|---:|---:|---:|
| gpt-oss-20b | 1 | 0.988944 | 0.951281 | 0.922462 |
| llama-3-8b-instruct | 1 | 0.987787 | 0.951079 | 0.925328 |
| qwen3-8b | 1 | 0.988474 | 0.946273 | 0.926773 |
| gpt-oss-20b | 2 | 0.988886 | 0.950083 | 0.922616 |
| llama-3-8b-instruct | 2 | 0.987522 | 0.950493 | 0.925394 |
| qwen3-8b | 2 | 0.988288 | 0.946751 | 0.926749 |

## Lựa chọn sau audit

Soentityv1: macrodelta chỉ~1e-6–5.5e-5, khôngbướcnhảy tiêu chípaper. Sohybrid:gpt/Qwen tăngFC/CC/SS nhỏ,LlamaFCrun2 giảmnhẹ; Faker vẫnngang/hơn phầnlớnmetric. PHONEuniqueness2000/2000 vàEMAILconsistency làcải thiệnquality thật, khôngchứngminhLLMthuần tốthơnFaker. LlamaSS~.9253/.9254 vẫn dưới.933paper; khácmodel/corpus,Qwenngoàipaper, khôngclaimreplicaexact.

**Giữtrial đãkiểm chứng:** novelty hiệnởpostprocessing/dataquality; chưa freshvalidation chochínhrulecanonical, chưaonlineartifactgate/costsafetymeasurement. Khôngthayofficial chỉtừmacrođãcao hoặcuniqueness. Modulepipeline antoàn mới chỉđềxuất/kếhoạch theo yêucầukếtphiên, chưa triểnkhai/test.
