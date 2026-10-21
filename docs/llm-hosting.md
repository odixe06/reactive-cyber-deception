# Sinh honeydata bằng LLM: API và tự host trên Kaggle

## 1. API (đang dùng)

| Provider | Model | Free tier đo được (2026-10-21) | Ghi chú |
|---|---|---|---|
| Gemini Developer API | `gemini-3.5-flash-lite` (mặc định) | 15 RPM, ~500 request/ngày; ~1–2 s/tài liệu | `gemini-2.5-*` đóng với user mới; Pro → 429 (cần billing); `gemini-3.8-flash` ~40 s/request |
| Gemini | `gemini-3.5-flash` | 5 RPM | thinking `low` |
| GroqCloud | `openai/gpt-oss-20b` (thay GPT-3.5) | 30 RPM, 1K RPD, 8K TPM, 200K TPD (token bucket) | `reasoning_effort=low`; ~200 tài liệu/ngày |
| GroqCloud | `qwen/qwen3.8-27b`, `openai/gpt-oss-120b` | như trên, quota riêng từng model | Groq đã bỏ Llama |

Cách đo quota: Gemini trả `quotaId`/`quotaValue` trong lỗi 429; Groq trả header `x-ratelimit-*`. Runner (`rcd/honeydata/generate.py`) giới hạn RPM/TPM phía client, retry theo `retryDelay`, và **dừng sạch** khi gặp quota ngày → chạy lại để resume.

## 2. Tự host trên Kaggle 2×T4 — phương án (CHƯA chạy thật, theo yêu cầu user 2026-10-21)

Model mục tiêu: Llama-3.1-8B-Instruct (thay Llama3 8B của bài), Qwen3-8B, Mistral-7B-Instruct-v0.3.

### Ràng buộc phần cứng
- T4: 16 GB, sm_75, **không có bf16** → chạy fp16. vLLM yêu cầu compute capability ≥ 7.5 nên T4 vẫn nằm trong phạm vi hỗ trợ; engine V1 trên SM75 chưa có xác nhận chính thức.
- 8B fp16 ≈ 16 GB trọng số → cần tensor parallel 2 (≈ 8 GB/GPU + KV cache) với `--max-model-len 4096`, `--gpu-memory-utilization 0.90`, `--enforce-eager`, `--disable-custom-all-reduce`.

### Thứ tự thử (dừng ở phương án đầu tiên chạy được)
1. **vLLM** (bản cài sẵn hoặc pip, *không cài lại torch*), `tensor_parallel_size=2`, `dtype=float16`, offline `LLM.chat()` cho batch. Có thể dùng lớp tương thích cộng đồng `kaggle-vllm` (không chính thức).
2. **vLLM + model lượng tử AWQ/GPTQ 4-bit** (~5–6 GB): 1 model/GPU, chạy 2 model song song.
3. **llama.cpp server** (GGUF Q8_0/Q6_K, build CUDA): ổn định trên T4, OpenAI-compatible `/v1/chat/completions`.
4. **transformers + accelerate** (`device_map="auto"`): chậm nhưng chắc chạy.

### Nguồn trọng số
- Ưu tiên **Kaggle Models** gắn vào notebook (không tốn băng thông tải; Llama cần account đồng ý license trên Kaggle).
- Hoặc Hugging Face khi bật internet: Qwen3-8B (Apache-2.0, không gated); Llama/Mistral chính thức là gated → cần `HF_TOKEN` đã được duyệt, nếu không dùng mirror không gated (vẫn chịu license gốc).
- Qwen3: tắt thinking (`chat_template_kwargs={"enable_thinking": False}`).

### Hai chế độ
- **Batch** (chính, cho Exp3): đóng gói corpus + `rcd/honeydata/{sanitize,prompts}.py` thành dataset Kaggle; kernel GPU sinh toàn bộ 1000 tài liệu ra JSONL cùng schema với `generate.py`; kéo output về rồi chạy `rcd.honeydata.evaluate`. Không cần mở endpoint ra ngoài.
- **Live** (cho demo real-time của clone generator): `vllm serve` OpenAI-compatible trong kernel + tunnel (cloudflared quick tunnel) → đặt `KAGGLE_LLM_BASE_URL`; provider `openai:<model>`. Việc mở endpoint ra ngoài từ Kaggle cần đối chiếu điều khoản sử dụng của Kaggle; ưu tiên batch.

### Vận hành Kaggle
- Quota GPU theo account, làm mới hằng tuần; mỗi account chạy **tối đa 2 GPU session cùng lúc** (push thứ 3 bị từ chối `Maximum batch GPU session count of 2 reached.`) → nhiều kernel song song thì chia ra nhiều account, 2 kernel/account.
- Bài học runtime: pin `docker_image` theo digest; khai báo accelerator cả trong `kernel-metadata.json` (`machine_shape: "NvidiaTeslaT4"`, sai tên sẽ âm thầm thành 1 P100) lẫn `nb.metadata["kaggle"]`; assert đúng 2×T4 (7, 5) ở cell đầu; không cài lại torch của image (stack phụ như vLLM cài vào venv riêng).
- Model Kaggle Models gắn qua `model_sources`; model gated (Llama) chỉ mount khi account đã đồng ý license trên trang model.
Chỉ dùng account trong phạm vi chủ sở hữu cho phép và điều khoản của Kaggle.

### Tiêu chí "host thành công"
1. Kernel lên đúng 2×T4, load được model fp16 (hoặc phương án dự phòng) không OOM.
2. Sinh 10 tài liệu đầu của corpus, output đúng schema, `clean_output` sạch.
3. Đo throughput (tài liệu/phút) và thời gian khởi động model; ghi digest image đã chạy được.
