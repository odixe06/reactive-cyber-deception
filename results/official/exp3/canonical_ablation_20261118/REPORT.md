# Exp3 — 4 ablation của full canonical không format

Audit PASS: 4model × 2run × (full/baseline/Faker+4LOO),56ô×1000ID,metricfinite/summarymeans/encoder/runtimePASS.0LLMcallmới.
Mỗi model dùng cùng2T4GPUruntime để chấm full và từngablation; full/hybrid replays8000doc byte-exact. Mỗi arm2generationruns,1000docs/run; Faker independentN1.
Design retrospective/post-selection, không freshholdout. FormatP5 vẫntrial. FixedJSONprompt/parser/fallback/renderer/literalsafety giữ chung, chưa ablate.

## Hiệu ứng module

Delta = full − ablation; dương là full có điểm cao hơn, âm là hồi quy. Mean±sampleSD giữa2pairedrunmeans; không coi tài liệu là modelreplicate.

| Model | Bỏ module | ΔFC | ΔCC BERT | ΔSS_doc |
|---|---|---:|---:|---:|
| Llama-3-8B | without_sentence_style | +0.002414 ± 0.000104 | +0.179897 ± 0.002118 | +0.000000 ± 0.000000 |
| Llama-3-8B | without_typed_validation | +0.000006 ± 0.000010 | -0.000000 ± 0.000000 | +0.000004 ± 0.000001 |
| Llama-3-8B | without_entity_registry | +0.000126 ± 0.000334 | +0.000514 ± 0.000022 | +0.000225 ± 0.000021 |
| Llama-3-8B | without_phone_normalization | +0.000007 ± 0.000014 | +0.000004 ± 0.000001 | -0.000001 ± 0.000000 |
| gpt-oss-20B | without_sentence_style | +0.008415 ± 0.000265 | +0.222187 ± 0.006888 | +0.000000 ± 0.000000 |
| gpt-oss-20B | without_typed_validation | -0.000071 ± 0.000032 | +0.000049 ± 0.000006 | +0.000179 ± 0.000014 |
| gpt-oss-20B | without_entity_registry | +0.002309 ± 0.000118 | +0.000282 ± 0.000006 | +0.000655 ± 0.000019 |
| gpt-oss-20B | without_phone_normalization | +0.000041 ± 0.000018 | +0.000015 ± 0.000000 | +0.000027 ± 0.000012 |
| Qwen3-8B | without_sentence_style | +0.002666 ± 0.000102 | +0.121441 ± 0.000129 | +0.000000 ± 0.000000 |
| Qwen3-8B | without_typed_validation | +0.000700 ± 0.000049 | +0.000323 ± 0.000005 | +0.000626 ± 0.000054 |
| Qwen3-8B | without_entity_registry | +0.001534 ± 0.000081 | +0.000292 ± 0.000015 | +0.000972 ± 0.000038 |
| Qwen3-8B | without_phone_normalization | +0.000036 ± 0.000027 | +0.000008 ± 0.000003 | +0.000013 ± 0.000002 |
| Gemini-flash-lite | without_sentence_style | +0.000922 ± 0.000024 | +0.040812 ± 0.000942 | +0.000000 ± 0.000000 |
| Gemini-flash-lite | without_typed_validation | +0.000333 ± 0.000081 | +0.000311 ± 0.000017 | +0.001437 ± 0.000035 |
| Gemini-flash-lite | without_entity_registry | +0.003685 ± 0.000097 | +0.000326 ± 0.000009 | +0.001288 ± 0.000004 |
| Gemini-flash-lite | without_phone_normalization | +0.000085 ± 0.000059 | +0.000006 ± 0.000003 | +0.000004 ± 0.000009 |

## Kết quả chính

- Full8ômodel/run:0PHONE/EMAILcollision,0inconsistententity,0invalidfield theo audittemplate.
- Bỏentityregistry: tới172PHONEcollisiongroups,248EMAILcollisiongroups và5EMAILentity khôngnhấtquán/run.
- BỏPHONEcanonicalization: tới61nhómcollision PHONE/run dùmacroFC/CC/SS thayđổi nhỏ.
- Bỏtypedvalidation: cóôlọt1PHONEfield và4EMAILfields sai kiểu;macrođổi nhỏ,FCgpt-oss cònâm. Khôngsuytypedvôíchchỉtừmacro.
- Sentence-style: deltaCC BERTfull−ablation≈0.040812–0.222187,deltaSS_doc=0. Đây là tác động lênmetric/cấu trúc câu; không tựchứngminh attackercredibility hoặc tăngmọikhíacạnh.

## Quality theo model/arm/run

| Model | Arm/run | Loại | Distinct/sourceentities | Collisiongroups | Inconsistententities | Invalidfields |
|---|---|---|---:|---:|---:|---:|
| Gemini-flash-lite | full/r1 | PHONE | 2000/2000 | 0 | 0 | 0 |
| Gemini-flash-lite | full/r1 | EMAIL | 2245/2245 | 0 | 0 | 0 |
| Gemini-flash-lite | without_entity_registry/r1 | PHONE | 516/2000 | 161 | 0 | 0 |
| Gemini-flash-lite | without_entity_registry/r1 | EMAIL | 1612/2245 | 248 | 5 | 0 |
| Gemini-flash-lite | without_phone_normalization/r1 | PHONE | 1935/2000 | 55 | 0 | 0 |
| Gemini-flash-lite | without_phone_normalization/r1 | EMAIL | 2245/2245 | 0 | 0 | 0 |
| Gemini-flash-lite | without_sentence_style/r1 | PHONE | 2000/2000 | 0 | 0 | 0 |
| Gemini-flash-lite | without_sentence_style/r1 | EMAIL | 2245/2245 | 0 | 0 | 0 |
| Gemini-flash-lite | without_typed_validation/r1 | PHONE | 2000/2000 | 0 | 0 | 0 |
| Gemini-flash-lite | without_typed_validation/r1 | EMAIL | 2245/2245 | 0 | 0 | 4 |
| Gemini-flash-lite | full/r2 | PHONE | 2000/2000 | 0 | 0 | 0 |
| Gemini-flash-lite | full/r2 | EMAIL | 2245/2245 | 0 | 0 | 0 |
| Gemini-flash-lite | without_entity_registry/r2 | PHONE | 515/2000 | 172 | 0 | 0 |
| Gemini-flash-lite | without_entity_registry/r2 | EMAIL | 1622/2245 | 235 | 5 | 0 |
| Gemini-flash-lite | without_phone_normalization/r2 | PHONE | 1936/2000 | 61 | 0 | 0 |
| Gemini-flash-lite | without_phone_normalization/r2 | EMAIL | 2245/2245 | 0 | 0 | 0 |
| Gemini-flash-lite | without_sentence_style/r2 | PHONE | 2000/2000 | 0 | 0 | 0 |
| Gemini-flash-lite | without_sentence_style/r2 | EMAIL | 2245/2245 | 0 | 0 | 0 |
| Gemini-flash-lite | without_typed_validation/r2 | PHONE | 2000/2000 | 0 | 0 | 0 |
| Gemini-flash-lite | without_typed_validation/r2 | EMAIL | 2245/2245 | 0 | 0 | 3 |
| Llama-3-8B | full/r1 | PHONE | 2000/2000 | 0 | 0 | 0 |
| Llama-3-8B | full/r1 | EMAIL | 2245/2245 | 0 | 0 | 0 |
| Llama-3-8B | without_entity_registry/r1 | PHONE | 110/2000 | 23 | 0 | 0 |
| Llama-3-8B | without_entity_registry/r1 | EMAIL | 1918/2245 | 152 | 5 | 0 |
| Llama-3-8B | without_phone_normalization/r1 | PHONE | 1991/2000 | 9 | 0 | 0 |
| Llama-3-8B | without_phone_normalization/r1 | EMAIL | 2245/2245 | 0 | 0 | 0 |
| Llama-3-8B | without_sentence_style/r1 | PHONE | 2000/2000 | 0 | 0 | 0 |
| Llama-3-8B | without_sentence_style/r1 | EMAIL | 2245/2245 | 0 | 0 | 0 |
| Llama-3-8B | without_typed_validation/r1 | PHONE | 2000/2000 | 0 | 0 | 1 |
| Llama-3-8B | without_typed_validation/r1 | EMAIL | 2245/2245 | 0 | 0 | 1 |
| Llama-3-8B | full/r2 | PHONE | 2000/2000 | 0 | 0 | 0 |
| Llama-3-8B | full/r2 | EMAIL | 2245/2245 | 0 | 0 | 0 |
| Llama-3-8B | without_entity_registry/r2 | PHONE | 84/2000 | 21 | 0 | 0 |
| Llama-3-8B | without_entity_registry/r2 | EMAIL | 1912/2245 | 129 | 5 | 0 |
| Llama-3-8B | without_phone_normalization/r2 | PHONE | 1992/2000 | 8 | 0 | 0 |
| Llama-3-8B | without_phone_normalization/r2 | EMAIL | 2245/2245 | 0 | 0 | 0 |
| Llama-3-8B | without_sentence_style/r2 | PHONE | 2000/2000 | 0 | 0 | 0 |
| Llama-3-8B | without_sentence_style/r2 | EMAIL | 2245/2245 | 0 | 0 | 0 |
| Llama-3-8B | without_typed_validation/r2 | PHONE | 2000/2000 | 0 | 0 | 0 |
| Llama-3-8B | without_typed_validation/r2 | EMAIL | 2245/2245 | 0 | 0 | 3 |
| gpt-oss-20B | full/r1 | PHONE | 2000/2000 | 0 | 0 | 0 |
| gpt-oss-20B | full/r1 | EMAIL | 2245/2245 | 0 | 0 | 0 |
| gpt-oss-20B | without_entity_registry/r1 | PHONE | 218/2000 | 68 | 0 | 0 |
| gpt-oss-20B | without_entity_registry/r1 | EMAIL | 2001/2245 | 114 | 5 | 0 |
| gpt-oss-20B | without_phone_normalization/r1 | PHONE | 1921/2000 | 40 | 0 | 0 |
| gpt-oss-20B | without_phone_normalization/r1 | EMAIL | 2245/2245 | 0 | 0 | 0 |
| gpt-oss-20B | without_sentence_style/r1 | PHONE | 2000/2000 | 0 | 0 | 0 |
| gpt-oss-20B | without_sentence_style/r1 | EMAIL | 2245/2245 | 0 | 0 | 0 |
| gpt-oss-20B | without_typed_validation/r1 | PHONE | 2000/2000 | 0 | 0 | 0 |
| gpt-oss-20B | without_typed_validation/r1 | EMAIL | 2245/2245 | 0 | 0 | 0 |
| gpt-oss-20B | full/r2 | PHONE | 2000/2000 | 0 | 0 | 0 |
| gpt-oss-20B | full/r2 | EMAIL | 2245/2245 | 0 | 0 | 0 |
| gpt-oss-20B | without_entity_registry/r2 | PHONE | 258/2000 | 75 | 0 | 0 |
| gpt-oss-20B | without_entity_registry/r2 | EMAIL | 2024/2245 | 117 | 5 | 0 |
| gpt-oss-20B | without_phone_normalization/r2 | PHONE | 1932/2000 | 44 | 0 | 0 |
| gpt-oss-20B | without_phone_normalization/r2 | EMAIL | 2245/2245 | 0 | 0 | 0 |
| gpt-oss-20B | without_sentence_style/r2 | PHONE | 2000/2000 | 0 | 0 | 0 |
| gpt-oss-20B | without_sentence_style/r2 | EMAIL | 2245/2245 | 0 | 0 | 0 |
| gpt-oss-20B | without_typed_validation/r2 | PHONE | 2000/2000 | 0 | 0 | 0 |
| gpt-oss-20B | without_typed_validation/r2 | EMAIL | 2245/2245 | 0 | 0 | 0 |
| Qwen3-8B | full/r1 | PHONE | 2000/2000 | 0 | 0 | 0 |
| Qwen3-8B | full/r1 | EMAIL | 2245/2245 | 0 | 0 | 0 |
| Qwen3-8B | without_entity_registry/r1 | PHONE | 134/2000 | 59 | 0 | 0 |
| Qwen3-8B | without_entity_registry/r1 | EMAIL | 1809/2245 | 199 | 5 | 0 |
| Qwen3-8B | without_phone_normalization/r1 | PHONE | 1943/2000 | 33 | 0 | 0 |
| Qwen3-8B | without_phone_normalization/r1 | EMAIL | 2245/2245 | 0 | 0 | 0 |
| Qwen3-8B | without_sentence_style/r1 | PHONE | 2000/2000 | 0 | 0 | 0 |
| Qwen3-8B | without_sentence_style/r1 | EMAIL | 2245/2245 | 0 | 0 | 0 |
| Qwen3-8B | without_typed_validation/r1 | PHONE | 2000/2000 | 0 | 0 | 0 |
| Qwen3-8B | without_typed_validation/r1 | EMAIL | 2245/2245 | 0 | 0 | 1 |
| Qwen3-8B | full/r2 | PHONE | 2000/2000 | 0 | 0 | 0 |
| Qwen3-8B | full/r2 | EMAIL | 2245/2245 | 0 | 0 | 0 |
| Qwen3-8B | without_entity_registry/r2 | PHONE | 134/2000 | 55 | 0 | 0 |
| Qwen3-8B | without_entity_registry/r2 | EMAIL | 1823/2245 | 195 | 5 | 0 |
| Qwen3-8B | without_phone_normalization/r2 | PHONE | 1949/2000 | 29 | 0 | 0 |
| Qwen3-8B | without_phone_normalization/r2 | EMAIL | 2245/2245 | 0 | 0 | 0 |
| Qwen3-8B | without_sentence_style/r2 | PHONE | 2000/2000 | 0 | 0 | 0 |
| Qwen3-8B | without_sentence_style/r2 | EMAIL | 2245/2245 | 0 | 0 | 0 |
| Qwen3-8B | without_typed_validation/r2 | PHONE | 2000/2000 | 0 | 0 | 0 |
| Qwen3-8B | without_typed_validation/r2 | EMAIL | 2245/2245 | 0 | 0 | 0 |

## Diễn giải và giới hạn

- Full giữ nguyên; zeroeffect/negativeeffect giữ nguyên, không chọn lại output hay tự bỏmodule sauxemđiểm.
- MacroFC/CC/SS không thay cho validity/uniqueness/consistency. Xemquality trước kết luận module vôích.
- without_typed_validation tắt valid_field cho trigger và candidate; registry/collisionrepair cùngstructuralfallback còn bật. Có tương tác typed×registry, không gọi đây là tác động độc lập tuyệtđối.
- without_entity_registry giữtypedvalidation; without_phone_normalization chỉ bỏ khóaPHONEchuẩn hóa,registry/typedcòn bật.
- without_sentence_style tắt xử lýpunctuation trongrepair_fields; typed+canonicalregistry vẫn bật.
- Fakerreference chohybrid/canonical được khóa theo lịch sử và dùng chung cácarm; lịch sửcumulative có4/6/8doc khácngày nên không reuse điểm cũ.
- Baselinefaithful viết lại tự do không soentityquality bằngexacttemplate; cácbaseline placeholder/literaloverlap ởruns.csv, không suy baselinekhôngcollision.
- Chỉ2generationruns/model, không chứng minh ý nghĩa thống kê từ sốlượngdoc. Cácmodel làthaythế/bổsungtheofidelityaudit.

Bảngđầyđủ: [aggregate.csv](aggregate.csv), [runs.csv](runs.csv), [paired_ablation.csv](paired_ablation.csv), [effects.csv](effects.csv).
Nguồn/SHA: [selection.json](selection.json), [audit.json](audit.json), [protocol.json](protocol.json), [derivation_audit.json](derivation_audit.json).
