# Sổ kernel Kaggle của dự án

Mỗi kernel **dự án này đã push** một dòng, thêm khi push, cập nhật trạng thái khi kéo output. Chỉ những kernel trong sổ là việc của dự án; session khác trên cùng account (dự án khác của user) bỏ qua. Lệnh chạy theo account: `python scripts/kaggle/kaggle_as.py <account> -- <lệnh>`; theo dõi + kéo output: `python scripts/kaggle_watch.py <owner>/<slug> ...` (→ `kaggle/out/<slug>/`). URL: `https://www.kaggle.com/code/<owner>/<slug>`.

Mỗi account tối đa 2 GPU session cùng lúc.

| Kernel | Push | Việc | Trạng thái | Output → nơi dùng |
|---|---|---|---|---|
| `minhtrit06/rcd-llamacpp-bench` v2 | 2026-10-22 02:44 | Benchmark llama.cpp gpt-oss-20b trên T4: np8 vs np16, np24 vs np32 (KV unified), 64 tài liệu v2; build từ source | RUNNING lúc dừng phiên (~27 phút build + ~25 phút đo) | `kaggle/out/rcd-llamacpp-bench/bench.json` → bảng trong [../llm-hosting.md](../llm-hosting.md) + skill `kaggle-llm-hosting` |
| `minhtrit06/rcd-llamacpp-bench` v1 | 2026-10-22 02:39 | như trên | COMPLETE nhưng không đo được: bản release llama.cpp cần GLIBC 2.38 (image Kaggle Ubuntu 22.04) → v2 build từ source | `kaggle/out/rcd-llamacpp-bench/llama_server_CUDA0.log` (v2 ghi đè khi kéo) |
| `odixeuit/rcd-exp3-gptoss-s1` | 2026-10-22 02:14 | Exp3 v2 gpt-oss-20b, llama.cpp (2 server, 1/GPU), shard 1/2, run 1+2 (500 tài liệu × 2) | RUNNING lúc dừng phiên | `kaggle/out/rcd-exp3-gptoss-s1/gpt-oss-20b__run{1,2}.jsonl` → import (xem [handover.md](handover.md)) |
| `odixeuit/rcd-exp3-gptoss-s0` | 2026-10-22 02:14 | như trên, shard 0/2 | RUNNING lúc dừng phiên | `kaggle/out/rcd-exp3-gptoss-s0/` |
| `odixeuit/rcd-exp3-selfhosted` | 2026-10-21 19:14 | Exp3 v2 Llama-3-8B vLLM TP2, run 1+2 | COMPLETE (3 h 2 phút) | `kaggle/out/exp3-selfhosted/` → đã import `results/exp3/v2/run{1,2}/generations/kaggle-vllm__llama-3-8b-instruct.jsonl` (1000 + 1000) |
| `takids1909/rcd-llm-probe-gptoss` v2 | 2026-10-21 19:35 | Probe gpt-oss-20b llama.cpp (build source, 1 GPU, 8 slot, 10 tài liệu v2) | COMPLETE: 3.73 tài liệu/phút, build 27 phút | `kaggle/out/probe-gptoss-v2/` |
| `takids1909/rcd-llm-probe-gptoss` v1 | 2026-10-21 | Probe gpt-oss: vLLM MXFP4 + llama.cpp | ERROR có kiểm soát: vLLM cần sm ≥ 8.0; CMake thiếu `cuda_driver` | log trong [../llm-hosting.md](../llm-hosting.md) |
| `minhtrit06/rcd-llm-probe-{boot,mount,fetch,hf,vllm}`, `takids1909/rcd-llm-probe-vllm`, `anhtruong1909/rcd-llm-probe-{hf,vllm}` | 2026-10-21 | Probe khả thi tự host (khởi động image, mount vs HF, transformers, vLLM v1–v4) | COMPLETE / dừng tay (v1) | kết quả trong [../llm-hosting.md](../llm-hosting.md) §2 |
