# Exp3 — full chính không format

Theo quyết định user2026-11-18: **full = hybrid + typed validation + canonical entity repair**, bỏformat. FormatP5 chuyểntrial; không sinh/chấm lại.
Lựa chọn sau khi đã xem kết quả/quality; không freshvalidation. Baseline và cumulative giữ nguyên. Nhánh cũ without_format nay làfull, không còn gọi làablation của chính nó.
4module leave-one-out đã audit: [báo cáo ablation](../canonical_ablation_20261118/REPORT.md). Fixed JSON scaffold chưa ablate; cumulative giữ riêng.

Mean ± sampleSD giữa2run means,1000doc/run; Faker independentN1. Không coi doc là modelreplicate.

| Model | Nhánh | FC | CC BERT | SS_doc |
|---|---|---:|---:|---:|
| Llama-3-8B | baseline | 0.822986 ± 0.000168 | 0.818155 ± 0.002033 | 0.919472 ± 0.000990 |
| gpt-oss-20B | baseline | 0.905941 ± 0.000296 | 0.747286 ± 0.004769 | 0.924913 ± 0.000086 |
| Qwen3-8B | baseline | 0.733350 ± 0.001475 | 0.914873 ± 0.000597 | 0.942107 ± 0.000230 |
| Llama-3-8B | full | 0.987654 ± 0.000187 | 0.950786 ± 0.000415 | 0.925361 ± 0.000046 |
| gpt-oss-20B | full | 0.988915 ± 0.000041 | 0.950682 ± 0.000847 | 0.922539 ± 0.000109 |
| Qwen3-8B | full | 0.988381 ± 0.000131 | 0.946512 ± 0.000339 | 0.926761 ± 0.000017 |
| Gemini-flash-lite | baseline | 0.954593 ± 0.000702 | 0.883322 ± 0.001951 | 0.922327 ± 0.000044 |
| Gemini-flash-lite | full | 0.990382 ± 0.000266 | 0.943121 ± 0.000690 | 0.926876 ± 0.000056 |

Full mới cả8ômodel/run có PHONE2000entity/EMAIL2245entity,0normalizedcollision/0inconsistency/0invalidfield theo audittemplate. Không suy từ đó baseline faithful không collision.
Gemini fullmới FC0.990382/CC0.943121/SS0.926876 đều cao hơnbaseline0.954593/0.883322/0.922327; placeholder/literaloverlap0/0 so baseline16/2doc run1,11/1doc run2.
Không tuyên bố mọi model tăng mọi metric: Qwen SS có thể giảm so baseline; xem bảng/paired_baseline.csv.
Metric/encoder giống nhau; Gemini baseline/full cùngsessionGPU,3modelcũ baseline/full từcácsessionlịch sử khác nhau; cógiớihạnso sánhcrosssession.
P5 regression/điểm cũ và ánh xạSHA giữ tại [trial](../../../trial/exp3/format_p5_demoted_20261118/relocation.json).
Nguồn/SHA ở [selection.json](selection.json), quality ở [audit.json](audit.json), metric ở [aggregate.csv](aggregate.csv).
