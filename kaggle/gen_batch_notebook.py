"""Exp3 honeydata with a self-hosted model on Kaggle 2xT4 (vLLM, tensor parallel 2), docs/llm-hosting.md.

The paper's Llama3 8B is the only Exp3 model that can be self-hosted (the others are closed APIs).
One kernel loads the model once and generates every corpus document for each run, with the same
prompt, sanitizer and sampling parameters as rcd.honeydata.generate (per-request seeds make runs
reproducible and distinct). Weights come from Hugging Face; vLLM is installed with uv in its own
venv (see kaggle/probe_notebook.py for the measurements behind these choices).

    python kaggle/gen_batch_notebook.py --owner <user> --runs 1 2          # kaggle/build/exp3/{dataset,kernel}
    kaggle datasets create -p kaggle/build/exp3/dataset                    (as <owner>, once)
    kaggle kernels push -p kaggle/build/exp3/kernel                         (as <owner>)
    # after COMPLETE, pull the output, then convert it into results/official/exp3/v2/run<k>/generations/
    python kaggle/gen_batch_notebook.py --import-dir <pulled dir>
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import nbformat

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "kaggle"))
from probe_notebook import DOCKER_IMAGE, ENV, FETCH_MODEL, GUARD, HF_ALLOW, LOG, MODELS, VLLM_INSTALL  # noqa: E402
from rcd.honeydata.prompts import PROMPT_VERSION, build_messages, clean_output  # noqa: E402
from rcd.honeydata.sanitize import sanitize  # noqa: E402

DATASET_SLUG = "rcd-exp3-prompts-v2"
# v2 documents run to ~2k tokens, so the output budget is 4096 for every Exp3 v2 provider (same as the
# --max-tokens of the API runs); the context holds the longest prompt (~2.5k tokens) plus that budget.
PARAMS = {"temperature": 0.7, "top_p": 0.95, "max_tokens": 4096}
MAX_MODEL_LEN = 8192
CHUNK = 100                   # documents per vLLM call; each chunk is appended to the output file
WORKER_TIMEOUT_S = 6 * 3600
# Session budget (user, 2026-10-22: unattended runs must not waste GPU quota): set-up plus the documents at the
# measured rate, x1.3, plus llama.cpp's request-drain window. Past it, or STALL_S without a finished
# document, the notebook stops itself (GUARD). Explicit --budget-min must include the drain window too.
SETUP_MIN = {"vllm": 15, "llamacpp": 30}      # vLLM install + weights; llama.cpp source build 27 min + GGUF + load
DOCS_PER_MIN = {"vllm": 11.5, "llamacpp": 11.3}  # Llama-3 TP2: 2 x 1000 in 3 h; gpt-oss 2 x 16 slots: 11.3-12.1 (2026-10-22)
STALL_S = 20 * 60
REQUEST_TIMEOUT_S = 900       # one v2 document at 4096 tokens takes ~6 min on a busy slot


def budget_min(engine: str, docs: int) -> int:
    drain = REQUEST_TIMEOUT_S / 60 if engine == "llamacpp" else 0
    return math.ceil(SETUP_MIN[engine] + docs / DOCS_PER_MIN[engine] * 1.3 + drain)


WORKER = r'''import json, os, sys, time
def wlog(msg):
    print(f"WORKER {time.strftime('%H:%M:%S')} {msg}", flush=True)
from vllm import LLM, SamplingParams


def main():  # vLLM starts its engine with spawn: nothing may run at import
    cfg = json.load(open(sys.argv[1]))
    t0 = time.time()
    llm = LLM(model=cfg["path"], tensor_parallel_size=2, dtype="half", max_model_len=cfg["max_model_len"],
              gpu_memory_utilization=0.90, enforce_eager=True, disable_custom_all_reduce=True, seed=0)
    wlog(f"engine ready load_s={time.time() - t0:.1f}")
    p = cfg["params"]
    prompts = [json.loads(l) for l in open(cfg["prompts"])]
    shard = cfg.get("shard", [0, 1])
    prompts = [q for q in prompts if int(q["doc_id"][1:]) % shard[1] == shard[0]]
    for run in cfg["runs"]:
        out = f"{cfg['out_dir']}/{cfg['name']}__run{run}.jsonl"
        done = {json.loads(l)["doc_id"] for l in open(out)} if os.path.exists(out) else set()
        todo = [q for q in prompts if q["doc_id"] not in done]
        wlog(f"run {run}: {len(done)} done, {len(todo)} to generate")
        for i in range(0, len(todo), cfg["chunk"]):
            chunk, t1 = todo[i:i + cfg["chunk"]], time.time()
            sps = [SamplingParams(temperature=p["temperature"], top_p=p["top_p"], max_tokens=p["max_tokens"],
                                  seed=run * 100000 + int(q["doc_id"][1:])) for q in chunk]
            convs = [[{"role": "system", "content": q["system"]}, {"role": "user", "content": q["user"]}] for q in chunk]
            outs = llm.chat(convs, sps, chat_template_kwargs=cfg["chat_kwargs"], use_tqdm=False)
            dt = time.time() - t1
            n_tok = 0
            with open(out, "a") as fh:
                for q, o in zip(chunk, outs):
                    c = o.outputs[0]
                    n_tok += len(c.token_ids)
                    fh.write(json.dumps({"doc_id": q["doc_id"], "run": run, "raw": c.text, "finish": c.finish_reason,
                                         "usage": {"prompt": len(o.prompt_token_ids), "completion": len(c.token_ids)},
                                         "latency_s": round(dt / len(chunk), 3)}) + "\n")
            wlog(f"run {run}: {i + len(chunk)}/{len(todo)} chunk_s={dt:.1f} tok_per_s={n_tok / dt:.1f}")
    print("RESULT ok", flush=True)


if __name__ == "__main__":
    main()
'''

EXP3 = '''stage("exp3")
MODELS = json.loads(MODELS_JSON)
PARAMS = json.loads(PARAMS_JSON)
''' + FETCH_MODEL + '''
src = sorted(glob.glob("/kaggle/input/**/prompts.jsonl", recursive=True))
log("prompts file", hits=json.dumps(src))
assert len(src) == 1, "attach exactly one prompts dataset"
open("/tmp/exp3_worker.py", "w").write(WORKER)
for name in MODELS:
    stage(f"exp3:{name}")
    cfg = {"path": fetch_model(name), "name": name, "params": PARAMS, "chat_kwargs": MODELS[name]["chat_kwargs"],
           "prompts": src[0], "runs": RUNS, "out_dir": OUT, "chunk": CHUNK, "max_model_len": MAX_MODEL_LEN,
           "shard": SHARD}
    json.dump(cfg, open("/tmp/exp3_cfg.json", "w"))
    env = {**CLEAN, "NCCL_P2P_DISABLE": "1", "VLLM_WORKER_MULTIPROC_METHOD": "spawn", "PYTHONUNBUFFERED": "1"}
    def echo(l):
        if l.startswith("WORKER"):   # engine ready, then one line per chunk of CHUNK documents
            progress()
            return True
        return "ERROR" in l or "Error" in l
    rc, lines = run_streamed([f"{VENV}/bin/python", "/tmp/exp3_worker.py", "/tmp/exp3_cfg.json"],
                             f"{OUT}/vllm__{name}.log", "vllm", WORKER_TIMEOUT_S, env=env, echo=echo)
    progress(False)
    log("worker finished", rc=rc, ok=any(l.startswith("RESULT ok") for l in lines))
stage("done")'''

# gpt-oss-20b (GPT-3.5 stand-in): vLLM needs sm >= 8.0 for MXFP4, so llama.cpp serves the native MXFP4 GGUF.
# The model fits one T4 (11.3 GB), so each GPU runs its own server (data parallel, no cross-GPU traffic).
LLAMACPP_TAG = "b11796"        # release the probe built from source (commit 0a1ef30, 2026-10-21)
GGUF_REVISION = "15dcfc7e7c608c6161507211ed43c5b590801b4b"
SLOT_CTX = 8192                # longest v2 prompt ~2.5k tokens + 4096 output budget (reasoning included)
# Parallel slots per server, largest first. Benchmark 2026-10-22 (docs/llm-hosting.md): 16 slots 5.08 docs/min per
# GPU vs 8 slots 4.44 and 32 slots with a unified KV 4.64; 24 x 8192 does not fit.
SLOTS = [16, 12, 8]

GPTOSS_SETUP = '''stage("llamacpp_setup")
import concurrent.futures as cf, queue, urllib.request, huggingface_hub
MODEL = json.loads(MODEL_JSON)
PARAMS = json.loads(PARAMS_JSON)
LLAMA = "/tmp/llama.cpp"
REL = f"https://github.com/ggml-org/llama.cpp/releases/download/{LLAMACPP_TAG}"

def release_binary():
    rc, _ = run_streamed(f"mkdir -p {LLAMA}/rel && cd {LLAMA}/rel && "
                         f"curl -sSfL {REL}/llama-{LLAMACPP_TAG}-bin-ubuntu-cuda-12.8-x64.tar.gz | tar xz && "
                         f"curl -sSfL {REL}/cudart-llama-{LLAMACPP_TAG}-bin-ubuntu-cuda-12.8-x64.tar.gz | tar xz",
                         f"{OUT}/llamacpp_build.log", "release", 900, env=CLEAN)
    bins = glob.glob(f"{LLAMA}/rel/**/llama-server", recursive=True)
    if rc != 0 or not bins:
        return None
    libs = sorted({os.path.dirname(p) for p in glob.glob(f"{LLAMA}/rel/**/*.so*", recursive=True)})
    # the release is built on Ubuntu 24.04 (GLIBC 2.38); the Kaggle image (22.04) cannot load it (2026-10-22)
    v = subprocess.run([bins[0], "--version"], capture_output=True, text=True,
                       env={**CLEAN, "LD_LIBRARY_PATH": ":".join(libs + [CLEAN.get("LD_LIBRARY_PATH", "")])})
    log("release binary", rc=v.returncode, out=(v.stdout + v.stderr).strip().splitlines()[-1][:200] if (v.stdout + v.stderr).strip() else "")
    return (bins[0], libs) if v.returncode == 0 else None

def source_binary():   # ~27 min on the 4 Kaggle CPUs (probe 2026-10-21); the path that works on Kaggle
    nvcc = shutil.which("nvcc") or sorted(glob.glob("/usr/local/cuda*/bin/nvcc"))[0]
    rc, _ = run_streamed(f"git clone --depth 1 --branch {LLAMACPP_TAG} https://github.com/ggml-org/llama.cpp {LLAMA}/src && "
                         f"cmake -S {LLAMA}/src -B {LLAMA}/src/build -DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=75 -DLLAMA_CURL=OFF "
                         f"-DGGML_CUDA_NO_VMM=ON -DCMAKE_BUILD_TYPE=Release -DCMAKE_CUDA_COMPILER={nvcc} && "
                         f"cmake --build {LLAMA}/src/build -j4 --target llama-server",
                         f"{OUT}/llamacpp_build.log", "build", 3000, env=CLEAN,
                         echo=lambda l: any(w in l for w in ("error", "Error", "Built target")))
    return (f"{LLAMA}/src/build/bin/llama-server", [f"{LLAMA}/src/build/bin"]) if rc == 0 else None

def start(binary, libs, dev, port, slots, ctx=None, extra=()):
    """One llama-server on one GPU; None when it exits or never turns healthy (e.g. OOM for the slots)."""
    env = {**CLEAN, "LD_LIBRARY_PATH": ":".join(libs + [CLEAN.get("LD_LIBRARY_PATH", "")])}
    p = subprocess.Popen([binary, "-m", GGUF_PATH, "-ngl", "99", "-dev", dev, "-c", str(ctx or slots * SLOT_CTX),
                          "-np", str(slots), "--jinja", "--host", "127.0.0.1", "--port", str(port), *extra],
                         stdout=open(f"{OUT}/llama_server_{dev}.log", "a"), stderr=subprocess.STDOUT, env=env,
                         start_new_session=True)
    t0 = time.time()
    while time.time() - t0 < 900:
        if p.poll() is not None:
            log("server exited", dev=dev, slots=slots, rc=p.returncode)
            return None
        try:
            if json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=5).read()).get("status") == "ok":
                log("server ready", dev=dev, slots=slots, load_s=round(time.time() - t0, 1), gpu=gpu_state())
                return p
        except Exception:
            pass
        time.sleep(3)
    os.killpg(p.pid, signal.SIGKILL)
    log("server not healthy in 900 s", dev=dev, slots=slots)
    return None

def bring_up(binary, libs):
    """Largest slot count that starts on CUDA0, then the same on CUDA1: [(port, slots, proc)]."""
    for slots in SLOTS:
        p0 = start(binary, libs, "CUDA0", 8080, slots)
        if p0:
            p1 = start(binary, libs, "CUDA1", 8081, slots)
            return [(8080, slots, p0)] + ([(8081, slots, p1)] if p1 else [])
    return []

t0 = time.time()
GGUF_PATH = huggingface_hub.hf_hub_download(MODEL["gguf"][0], MODEL["gguf"][1], revision=GGUF_REVISION,
                                            local_dir="/tmp/models/gguf")
log("gguf downloaded", s=round(time.time() - t0, 1), GB=round(os.path.getsize(GGUF_PATH) / 2**30, 2))
def ask(port, run, q):
    body = {"messages": [{"role": "system", "content": q["system"]}, {"role": "user", "content": q["user"]}],
            "temperature": PARAMS["temperature"], "top_p": PARAMS["top_p"], "max_tokens": PARAMS["max_tokens"],
            "seed": run * 100000 + int(q["doc_id"][1:]), "chat_template_kwargs": MODEL["chat_kwargs"]}
    t = time.time()
    req = urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    r = json.loads(urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT_S).read())
    m, u = r["choices"][0], r.get("usage") or {}
    return {"doc_id": q["doc_id"], "run": run, "raw": m["message"].get("content") or "", "finish": m.get("finish_reason"),
            "usage": {"prompt": u.get("prompt_tokens"), "completion": u.get("completion_tokens")},
            "reasoning_chars": len(m["message"].get("reasoning_content") or ""), "latency_s": round(time.time() - t, 2),
            "server": port}'''

GPTOSS_GEN = '''servers, how = [], None
for how, get in (("release", release_binary), ("source", source_binary)):
    t0 = time.time()
    b = get()
    log("binary", how=how, ok=bool(b), s=round(time.time() - t0, 1))
    servers = bring_up(*b) if b else []
    if servers:
        break
assert servers, "no llama-server came up, see llama_server_*.log and llamacpp_build.log"

stage("gptoss_gen")
src = sorted(glob.glob("/kaggle/input/**/prompts.jsonl", recursive=True))
log("prompts file", hits=json.dumps(src))
assert len(src) == 1, "attach exactly one prompts dataset"
prompts = [json.loads(l) for l in open(src[0])]
jobs = queue.Queue()
for run in RUNS:
    out = f"{OUT}/{NAME}__run{run}.jsonl"
    done = {json.loads(l)["doc_id"] for l in open(out)} if os.path.exists(out) else set()
    mine = [q for q in prompts if int(q["doc_id"][1:]) % SHARD[1] == SHARD[0] and q["doc_id"] not in done]
    log("run", run=run, shard=f"{SHARD[0]}/{SHARD[1]}", done=len(done), todo=len(mine))
    for q in mine:
        jobs.put((run, q))
total, lock, st, t1 = jobs.qsize(), threading.Lock(), {"n": 0, "tok": 0, "err": 0}, time.time()

def worker(port):
    while not draining(REQUEST_TIMEOUT_S):
        try:
            run, q = jobs.get_nowait()
        except queue.Empty:
            return
        rec = None
        for attempt in range(3):
            try:
                rec = ask(port, run, q)
                break
            except Exception as e:
                log("request failed", doc=q["doc_id"], run=run, port=port, attempt=attempt, err=repr(e)[:200])
                time.sleep(5)
        with lock:
            if rec is None:
                st["err"] += 1
                continue
            with open(f"{OUT}/{NAME}__run{run}.jsonl", "a") as fh:
                fh.write(json.dumps(rec) + "\\n")
            progress()
            st["n"] += 1
            st["tok"] += rec["usage"]["completion"] or 0
            if st["n"] % 25 == 0 or st["n"] == total:
                dt = time.time() - t1
                log("progress", done=f"{st['n']}/{total}", docs_per_min=round(st["n"] / dt * 60, 2),
                    tok_per_s=round(st["tok"] / dt, 1), errors=st["err"], gpu=gpu_state())

threads = [threading.Thread(target=worker, args=(port,)) for port, slots, _ in servers for _ in range(slots)]
progress()
for t in threads:
    t.start()
for t in threads:
    t.join()
dt = time.time() - t1
summary = {"binary": how, "servers": [(port, slots) for port, slots, _ in servers], "docs": st["n"], "errors": st["err"],
           "left": jobs.qsize(),
           "gen_s": round(dt, 1), "docs_per_min": round(st["n"] / dt * 60, 2), "tok_per_s": round(st["tok"] / dt, 1)}
log("RESULT", **{k: json.dumps(v) for k, v in summary.items()})
json.dump({"info": INFO, "gptoss": summary}, open(f"{OUT}/probe.json", "w"), indent=2)
for _, _, p in servers:
    os.killpg(p.pid, signal.SIGKILL)
stage("done")'''

# Benchmark for the T4 serving configuration (user, 2026-10-22: find the best set-up by experiment): the two
# GPUs serve two configurations side by side on the same documents; each pair runs in turn.
BENCH = [
    [{"name": "np8", "slots": 8}, {"name": "np16", "slots": 16}],
    [{"name": "np24", "slots": 24}, {"name": "np32-kvu", "slots": 32, "ctx": 32 * 4096, "extra": ["--kv-unified"]}],
]
BENCH_DOCS = 64

GPTOSS_BENCH = '''stage("gptoss_bench")
b = release_binary() or source_binary()
assert b, "no llama.cpp binary"
prompts = json.loads(BENCH_PROMPTS_JSON)
results = []

def measure(c, port, p, vram):
    if p is None:
        return {**c, "ok": False}
    def safe(q):
        try:
            r = ask(port, 1, q)
            progress()
            return r
        except Exception as e:
            return {"error": repr(e)[:200], "usage": {"completion": 0}, "finish": None}
    t0 = time.time()
    with cf.ThreadPoolExecutor(c["slots"]) as ex:
        recs = list(ex.map(safe, prompts))
    dt = time.time() - t0
    tok = sum(r["usage"]["completion"] or 0 for r in recs)
    return {**c, "ok": True, "vram_after_load": vram, "docs": len(recs), "errors": sum("error" in r for r in recs),
            "finish_length": sum(r["finish"] == "length" for r in recs), "gen_s": round(dt, 1),
            "docs_per_min": round(len(recs) / dt * 60, 2), "tok_per_s": round(tok / dt, 1)}

for pair in BENCH:
    procs = [(c, port, start(*b, dev, port, c["slots"], c.get("ctx"), c.get("extra", [])))
             for (dev, port), c in zip((("CUDA0", 8080), ("CUDA1", 8081)), pair)]
    vram = gpu_state()
    progress()
    with cf.ThreadPoolExecutor(2) as ex:
        res = list(ex.map(lambda a: measure(*a, vram), procs))
    for _, _, p in procs:
        if p is not None:
            os.killpg(p.pid, signal.SIGKILL)
    time.sleep(5)
    for r in res:
        log("bench", **{k: json.dumps(v) for k, v in r.items()})
    results += res
    json.dump({"info": INFO, "bench": results}, open(f"{OUT}/bench.json", "w"), indent=2)
    progress(False)   # the next pair's servers load before any document finishes
stage("done")'''


def prompts_file(corpus: Path, out: Path, strategy: str = "faithful") -> int:
    docs = [json.loads(line) for line in corpus.open()]
    with out.open("w") as fh:
        for d in docs:
            template, mapping = sanitize(d["text"], d["pii"])
            if strategy == "fields-json":
                from rcd.honeydata.processing import field_messages
                system, user = field_messages(template, mapping)
            else:
                system, user = build_messages(template)
            fh.write(json.dumps({"doc_id": d["doc_id"], "system": system, "user": user}) + "\n")
    return len(docs)


def doc_ids(ds: Path) -> list[str]:
    return [json.loads(line)["doc_id"] for line in (ds / "prompts.jsonl").open()]


def build(owner: str, models: list[str], runs: list[int], corpus: Path, out: Path, shard: tuple[int, int],
          bench: bool = False, budget: int | None = None, strategy: str = "faithful") -> None:
    ds = out / "dataset"
    ds.mkdir(parents=True, exist_ok=True)
    n = prompts_file(corpus, ds / "prompts.jsonl", strategy)
    dataset_slug = DATASET_SLUG + ("-fields" if strategy == "fields-json" else "")
    (ds / "dataset-metadata.json").write_text(json.dumps(
        {"title": dataset_slug, "id": f"{owner}/{dataset_slug}", "licenses": [{"name": "other"}]}, indent=2))
    if bench:   # llama.cpp serving benchmark on the first BENCH_DOCS documents, prompts inside the notebook
        slug, k = "rcd-llamacpp-bench", out / "kernel-llamacpp-bench"
        rows = [json.loads(line) for line in (ds / "prompts.jsonl").open()][:BENCH_DOCS]
        head = (f"MODEL_JSON = {json.dumps(json.dumps(MODELS['gpt-oss-20b']))}\nPARAMS_JSON = {json.dumps(json.dumps(PARAMS))}\n"
                f"LLAMACPP_TAG = {LLAMACPP_TAG!r}\nGGUF_REVISION = {GGUF_REVISION!r}\nSLOT_CTX = {SLOT_CTX}\n"
                f"SLOTS = {SLOTS!r}\nREQUEST_TIMEOUT_S = {REQUEST_TIMEOUT_S}\nBENCH = {BENCH!r}\nBENCH_PROMPTS_JSON = {json.dumps(json.dumps(rows))}\n")
        cells = (LOG, ENV, head + GPTOSS_SETUP, GPTOSS_BENCH)
        # pairs run one after the other; each ends with its slower configuration (8 slots on one GPU)
        budget = budget or budget_min("llamacpp", len(BENCH) * BENCH_DOCS * 2)
    elif models == ["gpt-oss-20b"]:   # llama.cpp, one kernel per shard of the documents
        slug, k = f"rcd-exp3-gptoss-s{shard[0]}", out / f"kernel-gptoss-s{shard[0]}"
        head = (f"MODEL_JSON = {json.dumps(json.dumps(MODELS['gpt-oss-20b']))}\nPARAMS_JSON = {json.dumps(json.dumps(PARAMS))}\n"
                f"NAME = 'gpt-oss-20b'\nRUNS = {runs!r}\nSHARD = {shard!r}\nLLAMACPP_TAG = {LLAMACPP_TAG!r}\n"
                f"GGUF_REVISION = {GGUF_REVISION!r}\nSLOT_CTX = {SLOT_CTX}\nSLOTS = {SLOTS!r}\n"
                f"REQUEST_TIMEOUT_S = {REQUEST_TIMEOUT_S}\n")
        cells = (LOG, ENV, head + GPTOSS_SETUP, GPTOSS_GEN)
        budget = budget or budget_min("llamacpp", len(runs) * sum(int(d[1:]) % shard[1] == shard[0] for d in doc_ids(ds)))
    else:
        assert "gpt-oss-20b" not in models, "gpt-oss-20b runs on llama.cpp in a kernel of its own"
        slug, k = "rcd-exp3-selfhosted", out / "kernel"
        if shard[1] > 1:
            slug += f"-s{shard[0]}"
        sel = {m: MODELS[m] for m in models}
        head = (f"MODELS_JSON = {json.dumps(json.dumps(sel))}\nPARAMS_JSON = {json.dumps(json.dumps(PARAMS))}\n"
                f"HF_ALLOW = {HF_ALLOW!r}\nRUNS = {runs!r}\nSHARD = {shard!r}\nCHUNK = {CHUNK}\nMAX_MODEL_LEN = {MAX_MODEL_LEN}\n"
                f"WORKER_TIMEOUT_S = {WORKER_TIMEOUT_S}\nWORKER = {WORKER!r}\n")
        cells = (LOG, ENV, VLLM_INSTALL, head + EXP3)
        count = sum(int(d[1:]) % shard[1] == shard[0] for d in doc_ids(ds))
        budget = budget or budget_min("vllm", len(runs) * len(models) * count)
    nb = nbformat.v4.new_notebook()
    if strategy == "fields-json":
        slug += "-fields"
    cells = (cells[0], f"BUDGET_S = {budget * 60}\nSTALL_S = {STALL_S}\n" + GUARD, *cells[1:])
    nb.cells = [nbformat.v4.new_code_cell(c) for c in cells]
    nb.metadata.update({
        "kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
        "language_info": {"name": "python", "version": "3.12"},
        "kaggle": {"accelerator": "nvidiaTeslaT4", "isGpuEnabled": True, "isInternetEnabled": True,
                   "language": "python", "sourceType": "notebook"},
    })
    k.mkdir(parents=True, exist_ok=True)
    nbformat.write(nb, k / "notebook.ipynb")
    (k / "kernel-metadata.json").write_text(json.dumps({
        "id": f"{owner}/{slug}", "title": slug, "code_file": "notebook.ipynb",
        "language": "python", "kernel_type": "notebook", "is_private": True, "enable_gpu": True,
        "enable_internet": True, "machine_shape": "NvidiaTeslaT4", "docker_image": DOCKER_IMAGE,
        "dataset_sources": [] if bench else [f"{owner}/{dataset_slug}"], "kernel_sources": [], "competition_sources": [],
        "model_sources": [],
    }, indent=2))
    print(f"wrote {ds} ({n} prompts) and {k}; session budget {budget} min, stall {STALL_S // 60} min")


def import_outputs(pulled: list[Path], results: Path, strategy: str = "faithful", corpus: Path | None = None) -> None:
    """<model>__run<k>.jsonl from one or more kernels (gpt-oss: one per shard) ->
    results/official/exp3/v2/run<k>/generations/kaggle-<engine>__<model>.jsonl, sorted by document."""
    groups: dict[tuple[str, str], dict] = {}
    docs = {d["doc_id"]: d for d in map(json.loads, corpus.open())} if strategy == "fields-json" else {}
    for d in pulled:
        for f in sorted(d.glob("*__run*.jsonl")):
            name, run = f.stem.rsplit("__run", 1)
            for line in f.open():
                r = json.loads(line)
                groups.setdefault((name, run), {})[r["doc_id"]] = r
    for (name, run), rows in sorted(groups.items()):
        engine = "llamacpp" if name == "gpt-oss-20b" else "vllm"
        suffix = "__fields-json" if strategy == "fields-json" else ""
        out = results / f"run{run}" / "generations" / f"kaggle-{engine}__{name}{suffix}.jsonl"
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("w") as fh:
            for _, r in sorted(rows.items()):
                output, error = clean_output(r["raw"]), None
                if strategy == "fields-json":
                    from rcd.honeydata.processing import render_fields
                    doc = docs[r["doc_id"]]
                    template, mapping = sanitize(doc["text"], doc["pii"])
                    try:
                        output = render_fields(r["raw"], template, mapping)
                    except (ValueError, TypeError) as e:
                        output, error = None, f"{type(e).__name__}: {e}"
                fh.write(json.dumps({
                    "doc_id": r["doc_id"], "provider": f"kaggle-{engine}:{MODELS[name]['hf']}",
                    "prompt_version": "v2-fields-json" if strategy == "fields-json" else PROMPT_VERSION,
                    "params": PARAMS, "created_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "output": output,
                    "raw": r["raw"], "usage": r["usage"], "finish": r["finish"], "error": error,
                    "latency_s": r["latency_s"]}, ensure_ascii=False) + "\n")
        print(f"{name} run {run}: {len(rows)} -> {out}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--owner")
    ap.add_argument("--models", nargs="+", choices=sorted(MODELS), default=["llama-3-8b-instruct"])
    ap.add_argument("--strategy", choices=["faithful", "fields-json"], default="faithful")
    ap.add_argument("--runs", nargs="+", type=int, default=[1, 2])
    ap.add_argument("--corpus", type=Path, default=ROOT / "data/corpus/docs_v2.jsonl")
    ap.add_argument("--out", type=Path, default=ROOT / "kaggle/build/exp3")
    ap.add_argument("--shard", nargs=2, type=int, default=[0, 1], metavar=("K", "N"),
                    help="this kernel generates the documents whose number %% N == K")
    ap.add_argument("--bench", action="store_true", help="llama.cpp serving benchmark kernel (gpt-oss-20b)")
    ap.add_argument("--budget-min", type=int, help="session budget (default: set-up + documents at the measured rate x1.3)")
    ap.add_argument("--import-dir", type=Path, nargs="+", help="convert pulled kernel outputs instead of building")
    ap.add_argument("--results", type=Path, default=ROOT / "results/official/exp3/v2")
    a = ap.parse_args()
    if a.import_dir:
        import_outputs(a.import_dir, a.results, a.strategy, a.corpus)
    else:
        build(a.owner, a.models, a.runs, a.corpus, a.out, tuple(a.shard), a.bench, a.budget_min, a.strategy)


if __name__ == "__main__":
    main()
