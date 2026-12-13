---
name: kaggle-llm-hosting
description: Self-host the paper's open LLMs on Kaggle 2x T4 (15 GB each) for Exp3 honeydata in batch — Llama-3-8B on vLLM, gpt-oss-20b on llama.cpp — pick the fastest T4 set-up, benchmark serving configurations, build/push/pull/import, diagnose a failed run from its log. Use when work involves "tự host model", vLLM or llama.cpp on Kaggle, T4 throughput, self-hosted Exp3 generation, or a Kaggle LLM kernel that hangs or fails.
---

# Self-hosted LLMs on Kaggle 2x T4

Account, quota, push/pull, the ledger and the 2-sessions-per-account rule live in the
`kaggle-notebook` skill; run every Kaggle command through `scripts/kaggle/kaggle_as.py <owner> --`.
For a completed kernel that needs a continuation, follow the pull, audit and 15-minute push wait in
[kaggle-notebook](../kaggle-notebook/SKILL.md).
Paths are repo-root. Measured numbers and the probe history: `docs/llm-hosting.md`.

## Choosing the T4×2 set-up (user, 2026-10-22: optimise by experiment)

A T4 has 15 GB, sm_75, no bf16; a session has 2 of them and 4 CPUs. Decide per model:

1. **Model fits one T4 with room for KV → one server per GPU (data parallel).** Two independent
   engines beat tensor parallel: no cross-GPU traffic, double the batch slots. gpt-oss-20b MXFP4
   GGUF (11.3 GB, the release format, so no fidelity loss) → two `llama-server`, `-dev CUDA0` / `CUDA1`.
2. **Model does not fit one T4 in its paper precision → tensor parallel 2.** Llama-3-8B fp16 (16 GB)
   → vLLM TP2. A 4-bit quant would fit one GPU but changes the model the paper used; keep fp16.
3. **Fill the batch, up to 16 slots.** Benchmark 2026-10-22 (gpt-oss-20b, one T4, 64 v2 documents):
   8 slots 4.44 docs/min, **16 slots 5.08**, 32 slots with `--kv-unified` 4.64, 24 × 8192 does not fit
   (14.5 GB used at 16). Keep `SLOTS = [16, 12, 8]` in `kaggle/gen_batch_notebook.py` (step down on
   start-up failure), `SLOT_CTX` 8192 per slot (longest v2 prompt ~2.5k + 4096 output). The real run:
   2 servers × 16 slots = 11.3–12.1 docs/min per kernel, 1000 documents in ~85 min after a 27 min build.
4. **Bound the session.** Every kernel stops itself past its budget or after 20 min without a finished
   document (guard: `kaggle-notebook` skill). After a run, write its measured docs/min into
   `DOCS_PER_MIN` so the next budget is tight.
5. **Spread documents over kernels, not runs over time.** Shard with `--shard K N`; each kernel
   holds both runs of its shard; 2 kernels per account.

### Benchmark a serving configuration

`python kaggle/gen_batch_notebook.py --owner <acct> --bench` builds `rcd-llamacpp-bench`: the two GPUs
serve two configurations side by side (pairs in `BENCH`) on the same `BENCH_DOCS` v2 prompts; `bench.json`
gives per configuration docs/min, tok/s, VRAM after load, errors, `finish=length`. Edit `BENCH` to test
another axis (slots, `--kv-unified`, `-ub`, flash attention), push, pull, then write the winner into
`SLOTS`/defaults and the table in `docs/llm-hosting.md`. Done when the table holds the measured row
for every configuration tried and the defaults match the best one.

## Recipes (measured)

- **Weights from Hugging Face at run time** (~220 MB/s with hf_xet; Kaggle Models mounts ~16 MB/s,
  gated ones absent until the account accepted the license). Llama-3-8B-Instruct =
  `NousResearch/Meta-Llama-3-8B-Instruct` (files identical to the gated `meta-llama` repo, user
  approved, Llama 3 Community License). gpt-oss GGUF `ggml-org/gpt-oss-20b-GGUF` pinned by revision.
- **vLLM** in its own venv made with uv, `PYTHONPATH`/`PYTHONSTARTUP` removed (the image's
  sitecustomize breaks `python -m venv`); vLLM 0.32.0 (torch 2.13+cu130, driver 580 runs it).
  `LLM(tensor_parallel_size=2, dtype="half", enforce_eager=True, disable_custom_all_reduce=True,
  gpu_memory_utilization=0.90)`, `NCCL_P2P_DISABLE=1`; TRITON_ATTN on sm_75; KV ~81k tokens. The
  worker script needs `if __name__ == "__main__":` (spawned engine re-imports it). Llama-3-8B Exp3 v2:
  2 × 1000 documents in 3 h (~185 tok/s). vLLM cannot run MXFP4 below sm 8.0 → gpt-oss on llama.cpp.
- **llama.cpp**: the release binaries need GLIBC 2.38 and the Kaggle image is Ubuntu 22.04 → build from
  source, tag `LLAMACPP_TAG`, `-DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=75 -DGGML_CUDA_NO_VMM=ON`
  (the image's toolkit has no `CUDA::cuda_driver` stub), `-j4 --target llama-server`: ~27 min. The
  notebook tries the release first (checks `--version`) and falls back to the build.
  `--jinja` + `chat_template_kwargs={"reasoning_effort": "low"}` matches the Groq runs; the final
  answer is in `content`, reasoning in `reasoning_content`.

## Steps

1. **Build.** Llama: `python kaggle/gen_batch_notebook.py --owner <user> --runs 1 2`. gpt-oss:
   `... --models gpt-oss-20b --runs 1 2 --shard K N` for each K. Both write the prompts dataset
   (`kaggle/build/exp3/dataset`, same sanitizer/prompt as `rcd.honeydata.generate`) and the kernel.
   Sampling: temperature 0.7, top_p 0.95, max_tokens 4096, per-request seed `run*100000 + doc number`.
2. **Dataset.** `kaggle datasets create -p kaggle/build/exp3/dataset` once per owner; wait for
   `kaggle datasets status` = ready before pushing a kernel that reads it.
3. **Push and watch** per the `kaggle-notebook` skill (ledger row at push).
4. **Pull and import.** `python kaggle/gen_batch_notebook.py --import-dir <pulled dir> [<dir> ...]`
   merges shards → `results/official/exp3/v2/run<k>/generations/kaggle-<vllm|llamacpp>__<model>.jsonl`
   (generate.py schema, `clean_output` applied). Done when each run file holds 1000 records.

## Diagnosing

Every notebook writes `probe.log` as `[HH:MM:SS +elapsed] [stage] msg key=value` with a 30 s
heartbeat (stage, RAM, per-GPU memory/utilisation); subprocess output stays in `pip_install.log`,
`vllm__<model>*.log`, `llamacpp_build.log`, `llama_server_CUDA<n>.log`. A cancelled session keeps no
log or output, so let a failing run end rather than stopping it when the cause is still unknown.
Start-up problems in isolation: `kaggle/probe_notebook.py --engines boot mount fetch` (minutes each).
