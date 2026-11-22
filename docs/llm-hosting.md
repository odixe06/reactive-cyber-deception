# Sinh honeydata bằng LLM: API và tự host trên Kaggle

## 0. Ghép model Exp3 (chỉ model của bài)

| Bài | Rebuild | Cách chạy | Đo được |
|---|---|---|---|
| Llama3 8B | `NousResearch/Meta-Llama-3-8B-Instruct` | Kaggle vLLM 0.32 TP2 fp16 | v2: 2 × 1000 tài liệu trong 3 h (~185 tok/s) |
| GPT-3.5 Turbo 0613 (đã ngừng) | `openai/gpt-oss-20b` | Kaggle llama.cpp, GGUF MXFP4 gốc, 1 server/GPU × 16 slot (Groq free chỉ ~62 tài liệu v2/ngày) | v2: 2 × 1000 tài liệu bằng 2 kernel (shard) trong ~1 h 55 phút mỗi kernel; 11.3–12.1 tài liệu/phút/kernel, mọi tài liệu `finish=stop` |
| Gemini 1.5 Pro (đã ngừng; Pro cần billing) | `gemini-3.5-flash-lite` | API free | ~500 tài liệu/ngày → ~4 ngày cho 2 run |

Smoke v2 (2 tài liệu): Gemini FC 0.88–0.97 SS 0.92; gpt-oss (Groq) FC 0.82–1.00 SS 0.93.

## Gemini bổ sung 2026-11-17

Modelget `gemini-3.5-flash-lite` PASS với keycũ và3keymới đượcuser cho phép từproject khác; credentialsngoàiGit.
RunnerExp3 dùng4key,14RPMglobal, cùngparams0.7/0.95/4096; pending2000fieldoutput chofull/ablation/cumulative.
500RPD/project làsốđocũ, chưa cóđoRPDmới; limitslàtheoproject ([Google](https://ai.google.dev/gemini-api/docs/rate-limits)).
Quota thực tế sẽ lưu alias/quotaId/quotaValue trong key_state.json khi429, khôngincredential. [Vận hành](operation/handover.md).

## 1. API

| Provider | Model | Free tier đo được (2026-10-21) | Ghi chú |
|---|---|---|---|
| Gemini Developer API | `gemini-3.5-flash-lite` (mặc định) | 15 RPM, ~500 request/ngày; ~1–2 s/tài liệu | `gemini-2.5-*` đóng với user mới; Pro → 429 (cần billing); `gemini-3.8-flash` ~40 s/request |
| Gemini | `gemini-3.5-flash` | 5 RPM | thinking `low` |
| GroqCloud | `openai/gpt-oss-20b` (thay GPT-3.5) | 30 RPM, 1K RPD, 8K TPM, 200K TPD (token bucket) | `reasoning_effort=low`; ~200 tài liệu/ngày |
| GroqCloud | `qwen/qwen3.8-27b`, `openai/gpt-oss-120b` | như trên, quota riêng từng model | Groq đã bỏ Llama |

Cách đo quota: Gemini trả `quotaId`/`quotaValue` trong lỗi 429; Groq trả header `x-ratelimit-*`. Runner (`rcd/honeydata/generate.py`) giới hạn RPM/TPM phía client, retry theo `retryDelay`, và **dừng sạch** khi gặp quota ngày → chạy lại để resume.

## 2. Tự host trên Kaggle 2×T4 — khả thi (probe 2026-10-21)

Chỉ model của bài (user, 2026-10-21): **Llama-3-8B-Instruct** tự host bằng vLLM; **gpt-oss-20b** (thay GPT-3.5) tự host bằng llama.cpp vì Groq free chỉ ~62 tài liệu v2/ngày. Qwen3-8B đã bổ sung faithful/hybrid đủ2×1000 (xem [results](results.md#exp3--qwen3-8b-bổ-sung-cohort-cải-tiến-được-chọn)); Mistral-7B chỉ probe. Batch Exp3: `kaggle/gen_batch_notebook.py` (dataset prompt private + kernel vLLM cho Llama / llama.cpp cho gpt-oss chia `--shard`, ghi output dần; `--import-dir` gộp shard và chuyển sang schema `generate.py`). Probe: `kaggle/probe_notebook.py` (engine `boot`, `mount`, `fetch`, `hf`, `vllm`; log có cấu trúc + heartbeat 30 s trong `probe.log`).

### Ràng buộc phần cứng
- T4: 16 GB, sm_75, **không có bf16** → chạy fp16. vLLM yêu cầu compute capability ≥ 7.5 nên T4 vẫn nằm trong phạm vi hỗ trợ; engine V1 trên SM75 chưa có xác nhận chính thức.
- 8B fp16 ≈ 16 GB trọng số → cần tensor parallel 2 (≈ 8 GB/GPU + KV cache) với `--max-model-len 4096`, `--gpu-memory-utilization 0.90`, `--enforce-eager`, `--disable-custom-all-reduce`.

### Thứ tự thử (dừng ở phương án đầu tiên chạy được)
1. **vLLM** (bản cài sẵn hoặc pip, *không cài lại torch*), `tensor_parallel_size=2`, `dtype=float16`, offline `LLM.chat()` cho batch. Có thể dùng lớp tương thích cộng đồng `kaggle-vllm` (không chính thức).
2. **vLLM + model lượng tử AWQ/GPTQ 4-bit** (~5–6 GB): 1 model/GPU, chạy 2 model song song.
3. **llama.cpp server** (GGUF Q8_0/Q6_K, build CUDA): ổn định trên T4, OpenAI-compatible `/v1/chat/completions`.
4. **transformers + accelerate** (`device_map="auto"`): chậm nhưng chắc chạy.

### Đo được (probe 2026-10-21)
| Probe | Kết quả |
|---|---|
| `boot` (image pin, không input) | cell đầu chạy ~8 s sau push; 2× Tesla T4 sm_75, driver 580.178, torch 2.10.0+cu128, Python 3.12.13, transformers 5.0.0, 4 CPU, `/tmp` ~1 TB, `/kaggle/working` 19.5 GB |
| `mount` (Qwen3-8B từ Kaggle Models) | mount tại `/kaggle/input/models/<handle>`; đọc **16.4 MB/s** (~16 phút/model 15 GB); `glob` đệ quy `/kaggle/input` mất ~2 phút |
| `fetch` | Llama-3 Kaggle **không mount** khi account chưa đồng ý license; Hugging Face (hf_xet, 8 luồng) Qwen3-8B 15.27 GB trong **70 s = 224 MB/s** |
| Lần probe đầu (3 model từ Kaggle Models, 2 kernel cùng lúc) | > 75 phút chưa xong (đọc mount chậm); session bị dừng tay → Kaggle không lưu log/output của session bị hủy |
| `vllm` v2 | `python -m venv` hỏng ở `ensurepip` (sitecustomize của image cần `wrapt`) → v3 dùng `uv` và env không có `PYTHONPATH` |
| `vllm` v3 | worker thiếu `if __name__ == "__main__"` → engine (spawn) lỗi bootstrapping; sửa ở v4 |
| `vllm` v4 (TP 2, fp16, eager, 60 request, prompt v1) | **chạy được**; backend TRITON_ATTN, KV ~81k token, load ~110 s: Llama-3-8B **54 tài liệu/phút** (273 tok/s), Qwen3-8B 47, Mistral-7B v0.3 31 |
| `hf` (transformers fp16, `device_map="auto"`, batch 10) | chạy được: Llama-3 9.4 tài liệu/phút, Qwen3 6.4, Mistral 3.9 (dự phòng) |
| `gptoss` v1 | vLLM: `gpt_oss_mxfp4` cần compute capability ≥ 8.0 → **không chạy trên T4**; llama.cpp: CMake thiếu `CUDA::cuda_driver` → v2 thêm `-DGGML_CUDA_NO_VMM=ON` |
| `gptoss` v2 (llama.cpp source, commit 0a1ef30 = tag b11796) | build 27 phút (`-j4`, sm_75); GGUF 11.3 GB tải 52 s; server 1 GPU 8 slot × 8192 ctx: 12.9 GB VRAM, load 21 s; 10 tài liệu v2 trong 161 s = **3.73 tài liệu/phút**, 81 tok/s; bước decode 68–76 ms với 8 request, 57 ms với 2; mọi tài liệu `finish=stop` |
| bench v1 (bản release b11796 `ubuntu-cuda-12.8-x64`) | **không chạy**: cần GLIBC 2.38 / GLIBCXX 3.4.32, image Kaggle là Ubuntu 22.04 → luôn build từ source |
| Exp3 v2 gpt-oss `rcd-exp3-gptoss-s{0,1}` (2026-10-22) | build source 26.5 phút; 2 server × 16 slot × 8192 ctx: 14.5 GB VRAM/card, load 6–30 s; 1000 tài liệu (shard × 2 run) trong 82–88 phút = 12.1 / 11.3 tài liệu/phút, 244 / 228 tok/s, 0 lỗi |
| Exp3 evaluate `rcd-exp3-eval` v1 (2026-10-22) | Faker + Llama-3, run 1 GPU0 / run 2 GPU1 song song: 75k câu × 2 encoder (BERT, MiniLM) + metric trong **6.5 phút** cả kernel (CPU local ~2 h/file) |

### Tối ưu trên 2×T4 (15 GB/card)

- Model vừa 1 card (gpt-oss-20b MXFP4 11.3 GB) → **1 server/GPU** (song song dữ liệu), không chia tensor: không có trao đổi giữa 2 GPU, gấp đôi số slot. Model không vừa 1 card ở độ chính xác của bài (Llama-3-8B fp16 16 GB) → TP2; lượng tử 4-bit sẽ vừa 1 card nhưng đổi model so với bài nên không dùng.
- Bước decode trên T4 gần như không tăng theo số request đồng thời → tăng slot tới khi hết VRAM: notebook thử `SLOTS = [16, 12, 8]` (8192 token/slot), giảm dần nếu server không lên.
- Chia tài liệu theo shard cho nhiều kernel (`--shard K N`), mỗi account 2 kernel.
- Benchmark cấu hình: `python kaggle/gen_batch_notebook.py --owner <acct> --bench` (2 GPU chạy 2 cấu hình song song trên cùng 64 tài liệu v2) → `bench.json`.

| Cấu hình (1 GPU) | tài liệu/phút | tok/s | VRAM sau load | Ghi chú |
|---|---|---|---|---|
| np8, ctx 8×8192 | 3.73 (probe, 10 tài liệu) | 81 | 12.9 GB | đo ở probe v2 |
| np8, ctx 8×8192 | 4.44 | 88 | 12.9 GB | bench v2 (64 tài liệu, `minhtrit06/rcd-llamacpp-bench`) |
| **np16, ctx 16×8192** | **5.08** | **107** | 14.5 GB | bench v2; **chọn** (`SLOTS[0]`). Chạy thật 1000 tài liệu: ~6 tài liệu/phút/GPU (đuôi batch ít hơn) |
| np24, ctx 24×8192 | — | — | — | không lên (hết VRAM) |
| np32 `--kv-unified`, ctx 131072 | 4.64 | 96 | ~14.5 GB | bench v2; chậm hơn np16 |

Kết luận: 16 slot × 8192 là điểm tối ưu trên 1 T4 cho gpt-oss-20b (thêm slot với KV chung không nhanh hơn). Mọi cấu hình 0 lỗi, 0 `finish=length`.

### Nguồn trọng số (chốt 2026-10-21)
- **Hugging Face khi chạy** (nhanh gấp ~14 lần mount Kaggle), không cần token:
  - Llama-3-8B-Instruct: `NousResearch/Meta-Llama-3-8B-Instruct`. **Mọi file** (4 safetensors, `config.json`, `generation_config.json`, tokenizer) trùng sha256/blob id với `meta-llama/Meta-Llama-3-8B-Instruct` (gated) → kết quả như bản chính thức. Mirror `unsloth/llama-3-8b-Instruct` trùng trọng số nhưng **khác** 4 file config/tokenizer → không dùng. License: Llama 3 Community License vẫn áp dụng (user đồng ý 2026-10-21); dùng nghiên cứu, không dùng output để huấn luyện LLM khác, phân phối lại phải kèm license + "Built with Meta Llama 3".
  - Qwen3-8B: `Qwen/Qwen3-8B` (Apache-2.0).
  - Mistral-7B-Instruct-v0.3: `mistralai/Mistral-7B-Instruct-v0.3` (Apache-2.0, nay không gated; chỉ tải `model*.safetensors`, bỏ bản trùng `consolidated.safetensors`). Kaggle Models chỉ có v0.1.
- Qwen3: tắt thinking (`chat_template_kwargs={"enable_thinking": False}`).

### Hai chế độ
- **Batch** (chính, cho Exp3): đóng gói corpus + `rcd/honeydata/{sanitize,prompts}.py` thành dataset Kaggle; kernel GPU sinh toàn bộ 1000 tài liệu ra JSONL cùng schema với `generate.py`; kéo output về rồi chạy `rcd.honeydata.evaluate`. Không cần mở endpoint ra ngoài.
- **Live** (cho demo real-time của clone generator): `vllm serve` OpenAI-compatible trong kernel + tunnel (cloudflared quick tunnel) → đặt `KAGGLE_LLM_BASE_URL`; provider `openai:<model>`. Việc mở endpoint ra ngoài từ Kaggle cần đối chiếu điều khoản sử dụng của Kaggle; ưu tiên batch.

### Vận hành Kaggle

- CLI local **2.2.5**; dùng `<owner>/<slug>/<version>` khi status/pull bằng chứng, helper tải mọi trang. [Nâng cấp và lệnh tương thích](operation/kaggle-cli-upgrade-20261027.md).
- Quota GPU theo account, làm mới hằng tuần; mỗi account chạy **tối đa 2 GPU session cùng lúc** (push thứ 3 bị từ chối `Maximum batch GPU session count of 2 reached.`) → nhiều kernel song song thì chia ra nhiều account, 2 kernel/account.
- Bài học runtime: pin `docker_image` theo digest; khai báo accelerator cả trong `kernel-metadata.json` (`machine_shape: "NvidiaTeslaT4"`, sai tên sẽ âm thầm thành 1 P100) lẫn `nb.metadata["kaggle"]`; assert đúng 2×T4 (7, 5) ở cell đầu; không cài lại torch của image (stack phụ như vLLM cài vào venv riêng).
- Model Kaggle Models gắn qua `model_sources`; model gated (Llama) chỉ mount khi account đã đồng ý license trên trang model.
Chỉ dùng account trong phạm vi chủ sở hữu cho phép và điều khoản của Kaggle.

### Tiêu chí "host thành công"
1. Kernel lên đúng 2×T4, load được model fp16 (hoặc phương án dự phòng) không OOM.
2. Sinh 10 tài liệu đầu của corpus, output đúng schema, `clean_output` sạch.
3. Đo throughput (tài liệu/phút) và thời gian khởi động model; ghi digest image đã chạy được.


## Fields-json / ngân sách đo 26/10/2026

Đổi output protocol làm tốc độ khác baseline toàn văn; không dùng số fields
để thay tốc độ baseline trong mọi kế hoạch.

| Cấu hình | Tốc độ đo | Ghi chú |
|---|---:|---|
| Llama fp16 TP2, fields pilot 2 × 100 | ~21 docs/min | chunk 294.4/274.3 s |
| gpt-oss MXFP4, 2 × 16 slot, fields pilot 2 × 100 | 32.85 docs/min | setup source build ~27 phút |
| gpt-oss cùng cấu hình, full hai shard | 26.66 / 28.74 docs/min | 799/800 output trước drain, chưa đủ 1000/kernel |

Budget 75 phút cũ quên 15 phút `REQUEST_TIMEOUT_S` dành cho drain, nên COMPLETE
vẫn thiếu ID. Công thức default đã cộng drain, explicit `--budget-min` cũng phải
cộng phần này. Lô bù 201/200 ID dùng guard 70 phút; không đổi prompt/model/seed.
[Bài học và nguyên nhân](lessons-learned.md#vận-hành--lưu-bằng-chứng),
[thiết kế/manifest](../results/trial/exp3/fields_full_20261026/README.md).
