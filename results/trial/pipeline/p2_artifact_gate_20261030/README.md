# P2 — cổng kiểm chứng honeydata tại sink ISO

Nhóm **đổi pipeline**: `LLM/renderer → gate → approved manifest (SHA-256) → verify trên đĩa → ISO`.
Code: `rcd/honeydata/gate.py`; nối vào `honeydata_iso()` khi `RCD_ARTIFACT_GATE=1`. Bất kỳ file bị
từ chối → 422 fail-closed, file vào `RUNTIME/quarantine/`. Policy cố định trước khi chấm: tên phải
thuộc asset manifest, không trùng, không rỗng, ≤ max(3× gốc, 4 KiB), không còn `[[TYPE_N]]`, không
có câu dẫn LLM, không chứa giá trị nhạy cảm gốc (literal, gộp hoa/thường-khoảng trắng, chuỗi số ≥7
có dấu phân cách).

## Lý do (rút từ đâu)

- Exp3 faithful: Llama 504–530 tài liệu còn placeholder, Qwen 845–862, 5 lần trùng NAME nguyên văn
  (audit cũ); các sửa chữa offline **không nằm trên đường deploy online**.
- Source: `honeydata_iso` ghi theo basename (trùng tên ghi đè), MANIFEST ghi tên gốc; không có
  budget byte. Guest `lab/vm/honeydata_sync.sh` `exit 0` nếu đĩa HONEYDATA không xuất hiện trong 2 s,
  tức **fail-open** và clone giữ file thật của golden image (chưa tái hiện trên VM; cần pilot).

## Kết quả đã chạy

`scripts/eval_artifact_gate_20261030.py` → `fixtures.json`, `exp3_offline.json`.

Fixture qua `honeydata_iso` thật (chỉ stub genisoimage): A để lọt **13/13** fixture xấu
(traversal → ghi basename, tên tuyệt đối → `x`, `payload.sh`, PII literal/hoa/thường/chữ số tách,
placeholder, rỗng, quá cỡ, thiếu file, sửa bytes sau approve). B chặn **13/13**, false reject 0/1.

Offline trên mọi output Exp3 đã sinh (không gọi LLM):

| Nguồn | Tài liệu qua gate | Asset 5 tài liệu bị fail-closed |
|---|---|---|
| Faithful Llama-3 (2 run) | 46.9 / 49.5% | 100 / 99.5% |
| Faithful Qwen3 | 15.5 / 13.8% | 100% |
| Faithful gpt-oss | 94.1 / 93.7% | 27.5 / 31% |
| Faithful Gemini | 98.2 / 98.8% (3 lần known value) | 9 / 5.5% |
| Hybrid/entity mọi model, Faker | **100%** | **0%** |

Không tính `groq__…` (pilot thiếu 943 ID). Gate chỉ phát hiện giá trị đã biết, không phát hiện PII
chưa gắn nhãn hay rò ngữ nghĩa.

## KVM pilot (đã chạy, N=1)

[KVM pilot](../kvm_pilot_20261030/README.md): không gate thì PII gốc vào `/srv/corp` của guest; có gate thì 422, không spawn QEMU. File
đã approve có hash khớp 5/5 trong guest. Chưa kiểm fail-open khi đĩa xuất hiện chậm.
