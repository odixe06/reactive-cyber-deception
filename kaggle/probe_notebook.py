"""Feasibility probe: can Kaggle 2xT4 host the self-hosted Exp3 models? (docs/llm-hosting.md §2)

Builds one notebook per engine (at most 2 batch GPU sessions per account run at once):
    boot  pinned image only, no inputs: hardware, versions, start-up time (no model)
    mount pinned image + Qwen3-8B from Kaggle Models: mount layout and read throughput (no model load)
    fetch Llama-3 Kaggle mount copied to /tmp with 8 threads vs Qwen3-8B downloaded from Hugging Face
    hf    transformers fp16, layers split over both T4 (device_map="auto")
    vllm  vLLM installed with uv in its own venv (the image's torch is left alone), tensor parallel 2;
          attention backends are tried in order until one loads on sm_75 (a hang stops the search)
hf and vllm download Llama-3-8B-Instruct, Qwen3-8B and Mistral-7B-Instruct-v0.3 from Hugging Face and generate
the first N corpus documents with the Exp3 prompt (v1-faithful).

Logging (every engine): each line is `[HH:MM:SS +elapsed] [stage] message key=value`, printed to the
kernel log and appended to /kaggle/working/probe.log; a heartbeat every 30 s reports the current stage,
host RAM and per-GPU memory/utilisation, so a hang shows where it stopped; errors carry the full
traceback; pip and vLLM subprocess output is streamed line by line (prefixed) and kept in
/kaggle/working/*.log. Results: /kaggle/working/probe.json + <model>__<engine>.jsonl (raw outputs).

    python kaggle/probe_notebook.py --owner <kaggle-user> --n 10 --engines boot mount
    kaggle kernels push -p kaggle/build/probe-boot      (authenticated as <owner>)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import nbformat

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rcd.honeydata.prompts import PROMPT_VERSION, build_messages  # noqa: E402
from rcd.honeydata.sanitize import sanitize  # noqa: E402

# Image observed to give 2x T4 with torch 2.10.0+cu128 / python 3.12.13 (verified 2026-09-29 on another project).
DOCKER_IMAGE = "gcr.io/kaggle-private-byod/python@sha256:37c64f7dd9c54116ecd1bcc88817c5469b88387388fade02bfa8bf3fc647d461"
# Weights come from Hugging Face at run time (~224 MB/s with hf_xet); Kaggle Models mounts read ~16 MB/s
# (probe-mount, 2026-10-21). The Kaggle handles are kept for the mount/fetch diagnostics only.
MODELS = {  # name -> HF repo, Kaggle Models handle, chat template kwargs
    # every weight, config and tokenizer file identical to the gated meta-llama/Meta-Llama-3-8B-Instruct
    # (sha256 / git blob ids, checked 2026-10-21; unsloth's mirror changes config and tokenizer files)
    "llama-3-8b-instruct": {"hf": "NousResearch/Meta-Llama-3-8B-Instruct", "kaggle": "metaresearch/llama-3/transformers/8b-chat-hf/1",
                            "chat_kwargs": {}},
    "qwen3-8b": {"hf": "Qwen/Qwen3-8B", "kaggle": "qwen-lm/qwen-3/transformers/8b/1",
                 "chat_kwargs": {"enable_thinking": False}},
    "mistral-7b-instruct-v0.3": {"hf": "mistralai/Mistral-7B-Instruct-v0.3", "chat_kwargs": {}},
    # GPT-3.5 Turbo stand-in (the Groq runs use the same model with reasoning_effort=low). The image's CUDA
    # toolkit has no libcuda stub, so llama.cpp is built with GGML_CUDA_NO_VMM (no CUDA::cuda_driver link).
    "gpt-oss-20b": {"hf": "openai/gpt-oss-20b", "gguf": ["ggml-org/gpt-oss-20b-GGUF", "gpt-oss-20b-MXFP4.gguf"],
                    "chat_kwargs": {"reasoning_effort": "low"}},
}
HF_ALLOW = ["*.json", "model*.safetensors", "tokenizer*", "*.txt", "*.jinja"]   # skips Mistral's consolidated.safetensors
PARAMS = {"temperature": 0.7, "top_p": 0.95, "max_tokens": 2048}   # same as the API runs (deviations H9)
WORKER_TIMEOUT_S = 900

LOG = '''import gc, glob, json, os, platform, shutil, signal, subprocess, sys, threading, time, traceback
T0 = time.time()
OUT = "/kaggle/working"
os.makedirs(OUT, exist_ok=True)
_LOGF = open(f"{OUT}/probe.log", "a", buffering=1)
_STAGE = ["start"]

def log(msg, **kv):
    line = (f"[{time.strftime('%H:%M:%S')} +{time.time() - T0:7.1f}s] [{_STAGE[0]}] {msg}"
            + "".join(f" {k}={v}" for k, v in kv.items()))
    print(line, flush=True)
    _LOGF.write(line + "\\n")

def stage(name, **kv):
    _STAGE[0] = name
    log("BEGIN", **kv)

def fail(what, e):
    log(f"ERROR {what}: {e!r}")
    for l in traceback.format_exc().rstrip().splitlines():
        log("  | " + l)

def gpu_state():
    r = subprocess.run("nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader,nounits",
                       shell=True, capture_output=True, text=True)
    return ";".join(f"{x.split(',')[0].strip()}MiB/{x.split(',')[1].strip()}%" for x in r.stdout.strip().splitlines()) or "n/a"

def _heartbeat():
    while True:
        time.sleep(30)
        try:
            m = {l.split(":")[0]: int(l.split()[1]) for l in open("/proc/meminfo") if l.startswith(("MemTotal", "MemAvailable"))}
            ram = f"{(m['MemTotal'] - m['MemAvailable']) / 2**20:.1f}GB"
        except Exception:
            ram = "n/a"
        log("heartbeat", ram=ram, gpu=gpu_state())

threading.Thread(target=_heartbeat, daemon=True).start()

def run_streamed(cmd, logfile, prefix, timeout, env=None, echo=lambda line: True):
    """Run cmd in its own process group; every output line goes to logfile, lines passing `echo` also to
    the notebook log. On timeout the whole group is killed (vLLM workers hold the GPUs otherwise)."""
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env,
                         shell=isinstance(cmd, str), start_new_session=True)
    lines = []
    def reader():
        with open(logfile, "a", buffering=1) as fh:
            for l in p.stdout:
                fh.write(l)
                lines.append(l.rstrip())
                if echo(l):
                    log(f"{prefix}| {l.rstrip()[:300]}")
    t = threading.Thread(target=reader, daemon=True)
    t.start()
    try:
        rc = p.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        rc = "timeout"
    t.join(10)
    return rc, lines

# The image's PYTHONPATH carries a sitecustomize that imports packages a fresh venv lacks (ensurepip
# failed on it, 2026-10-21): venv commands, vLLM and llama.cpp run without it.
CLEAN = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONSTARTUP", "PYTHONUSERBASE")}
CLEAN["PYTHONNOUSERSITE"] = "1"
log("notebook started", python=platform.python_version(), pid=os.getpid())'''

# Kaggle cannot stop a session from outside (kaggle-notebook skill) and nobody watches the long runs (user,
# 2026-10-22: never waste GPU quota), so a notebook bounds itself. The cell goes right after LOG, with
# BUDGET_S and STALL_S set in front of it.
GUARD = '''import psutil
DEADLINE = T0 + BUDGET_S
_PROGRESS = [None]

def progress(on=True):
    """Mark work done; once marked, STALL_S without another mark stops the notebook. on=False disarms."""
    _PROGRESS[0] = time.time() if on else None

def draining(margin_s):
    """True when a job of up to margin_s would no longer end before the deadline: take no new job."""
    return time.time() > DEADLINE - margin_s

def _guard():
    while True:
        time.sleep(15)
        now = time.time()
        why = "budget" if now > DEADLINE else "stall" if _PROGRESS[0] and now - _PROGRESS[0] > STALL_S else None
        if why:   # outputs already appended to /kaggle/working are kept; the session ends with the kernel
            log("GUARD stop", why=why, budget_s=BUDGET_S, stall_s=STALL_S, gpu=gpu_state())
            for c in psutil.Process().children(recursive=True):
                try:
                    c.kill()
                except Exception:
                    pass
            _LOGF.flush()
            os._exit(3)

threading.Thread(target=_guard, daemon=True).start()
log("guard armed", budget_min=round(BUDGET_S / 60), stall_min=round(STALL_S / 60))'''

ENV = '''stage("env")
t = time.time()
import torch
log("torch imported", s=round(time.time() - t, 1), torch=torch.__version__, cuda=torch.version.cuda)
n = torch.cuda.device_count()
INFO = {"python": platform.python_version(), "torch": torch.__version__, "cuda": torch.version.cuda, "n_gpus": n,
        "gpus": [f"{torch.cuda.get_device_name(i)} sm_{''.join(map(str, torch.cuda.get_device_capability(i)))}" for i in range(n)],
        "cpus": os.cpu_count(), "disk_tmp_gb": round(shutil.disk_usage("/tmp").free / 2**30, 1),
        "disk_working_gb": round(shutil.disk_usage(OUT).free / 2**30, 1)}
for l in subprocess.run("nvidia-smi", shell=True, capture_output=True, text=True).stdout.splitlines():
    log("nvidia-smi| " + l)
for k in ("transformers", "accelerate"):
    try:
        INFO[k] = __import__(k).__version__
    except Exception as e:
        INFO[k] = repr(e)
log("info", **{k: json.dumps(v) for k, v in INFO.items()})
log("python env", executable=sys.executable,
    **{k: os.environ.get(k) for k in ("PYTHONPATH", "PYTHONSTARTUP", "PYTHONUSERBASE", "LD_LIBRARY_PATH")})
for d in sorted(glob.glob("/kaggle/input/*/*/*/*/*")) or sorted(glob.glob("/kaggle/input/*")):
    log("input", path=d)
json.dump({"info": INFO}, open(f"{OUT}/probe.json", "w"), indent=2)
assert n == 2 and all(torch.cuda.get_device_capability(i) == (7, 5) for i in range(n)), f"need 2x T4, got {INFO['gpus']}"
log("hardware ok")'''

MOUNT = '''stage("mount")
def read_rate(path, cap=2 * 2**30):
    t, done, mark = time.time(), 0, 0
    for f in sorted(glob.glob(f"{path}/*.safetensors")):
        with open(f, "rb") as fh:
            while done < cap and (b := fh.read(64 * 2**20)):
                done += len(b)
                if done - mark >= 512 * 2**20:
                    mark = done
                    log("reading", file=os.path.basename(f), GB=round(done / 2**30, 2),
                        MBps=round(done / 2**20 / (time.time() - t), 1))
        if done >= cap:
            break
    return round(done / 2**20 / max(time.time() - t, 1e-6), 1), round(done / 2**30, 2)
for c in sorted(glob.glob("/kaggle/input/**/config.json", recursive=True)):
    d = os.path.dirname(c)
    files = {os.path.basename(f): round(os.path.getsize(f) / 2**30, 2) for f in glob.glob(f"{d}/*")}
    log("model dir", path=d, files=json.dumps(files))
    mbps, gb = read_rate(d)
    INFO.setdefault("models", {})[d] = {"files_gb": files, "read_MBps": mbps, "read_GB": gb}
    log("read throughput", MBps=mbps, GB=gb)
json.dump({"info": INFO}, open(f"{OUT}/probe.json", "w"), indent=2)
stage("done")'''

FETCH = '''import concurrent.futures as cf
def copy_parallel(src, dst, workers=8, cap_s=900):
    """Copy every file of src into dst with `workers` threads; log aggregate throughput every 15 s."""
    os.makedirs(dst, exist_ok=True)
    files = [f for f in glob.glob(f"{src}/*") if os.path.isfile(f)]
    total, done, t0, stop = sum(os.path.getsize(f) for f in files), [0], time.time(), [False]
    def one(f):
        with open(f, "rb") as a, open(f"{dst}/{os.path.basename(f)}", "wb") as b:
            while not stop[0] and (buf := a.read(16 * 2**20)):
                b.write(buf)
                done[0] += len(buf)
    with cf.ThreadPoolExecutor(workers) as ex:
        futs = [ex.submit(one, f) for f in files]
        while not all(f.done() for f in futs):
            time.sleep(15)
            el = time.time() - t0
            log("copy", GB=round(done[0] / 2**30, 2), of_GB=round(total / 2**30, 2), MBps=round(done[0] / 2**20 / el, 1))
            if el > cap_s:
                stop[0] = True
    el = time.time() - t0
    return {"GB": round(done[0] / 2**30, 2), "of_GB": round(total / 2**30, 2), "s": round(el, 1),
            "MBps": round(done[0] / 2**20 / el, 1), "complete": done[0] == total}

stage("fetch:kaggle-mount")
src = "/kaggle/input/models/" + KAGGLE_SRC
log("mount check", path=src, exists=os.path.isdir(src),
    listing=json.dumps(sorted(os.listdir(src)) if os.path.isdir(src) else sorted(glob.glob("/kaggle/input/models/*/*"))))
if os.path.isdir(src):
    INFO["kaggle_mount_parallel8"] = r = copy_parallel(src, "/tmp/m-kaggle")
    log("kaggle mount result", **r)
shutil.rmtree("/tmp/m-kaggle", ignore_errors=True)

stage("fetch:huggingface")
try:
    import huggingface_hub
    try:
        import hf_xet  # noqa: F401
        xet = True
    except ImportError:
        xet = False
    log("hub", version=huggingface_hub.__version__, hf_xet=xet)
    t0 = time.time()
    p = huggingface_hub.snapshot_download(HF_REPO, local_dir="/tmp/m-hf", max_workers=8,
                                          allow_patterns=["*.json", "*.safetensors", "tokenizer*", "*.txt", "*.model"])
    el = time.time() - t0
    gb = sum(os.path.getsize(f) for f in glob.glob(f"{p}/**", recursive=True) if os.path.isfile(f)) / 2**30
    INFO["hf_download"] = r = {"repo": HF_REPO, "GB": round(gb, 2), "s": round(el, 1), "MBps": round(gb * 1024 / el, 1), "hf_xet": xet}
    log("hf result", **r)
except Exception as e:
    fail("hf download", e)
json.dump({"info": INFO}, open(f"{OUT}/probe.json", "w"), indent=2)
stage("done")'''

FETCH_MODEL = '''def fetch_model(name):
    """Download the model's weights from Hugging Face into /tmp/models/<name> (cached for later attempts)."""
    import huggingface_hub
    repo, t0 = MODELS[name]["hf"], time.time()
    log("download start", repo=repo)
    path = huggingface_hub.snapshot_download(repo, local_dir=f"/tmp/models/{name}", max_workers=8, allow_patterns=HF_ALLOW)
    gb = sum(os.path.getsize(f) for f in glob.glob(f"{path}/**", recursive=True) if os.path.isfile(f)) / 2**30
    log("download done", repo=repo, GB=round(gb, 2), s=round(time.time() - t0, 1), MBps=round(gb * 1024 / (time.time() - t0), 1))
    return path
'''

PROMPTS_CELL = '''stage("prompts")
PROMPTS = json.loads(PROMPTS_JSON)
MODELS = json.loads(MODELS_JSON)
PARAMS = json.loads(PARAMS_JSON)
log("prompts", n=len(PROMPTS), models=list(MODELS))
''' + FETCH_MODEL + '''
def save_probe(results):
    json.dump({"info": INFO, "prompt_version": PROMPT_VERSION, "params": PARAMS, "n_prompts": len(PROMPTS),
               "results": results}, open(f"{OUT}/probe.json", "w"), indent=2)'''

HF = '''from collections import Counter
import transformers
from transformers import AutoModelForCausalLM, AutoTokenizer
from transformers.generation.streamers import BaseStreamer

class StepLog(BaseStreamer):
    """Logs generation progress every 128 decoding steps (the first put() is the prompt)."""
    def __init__(self):
        self.calls, self.t = 0, time.time()
    def put(self, value):
        self.calls += 1
        if self.calls > 1 and (self.calls - 1) % 128 == 0:
            log("generate step", step=self.calls - 1, tok_per_s_per_seq=round((self.calls - 1) / (time.time() - self.t), 1),
                gpu=gpu_state())
    def end(self):
        pass

def chat_text(tok, p, kw):
    msgs = [{"role": "system", "content": p["system"]}, {"role": "user", "content": p["user"]}]
    try:
        return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, **kw), "system"
    except Exception:  # templates without a system role (Mistral v0.1)
        msgs = [{"role": "user", "content": p["system"] + "\\n\\n" + p["user"]}]
        return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, **kw), "merged"

results = {}
for name, m in MODELS.items():
    stage(f"hf:{name}")
    rec, model = {"engine": "hf"}, None
    try:
        path = fetch_model(name)
        t0 = time.time()
        tok = AutoTokenizer.from_pretrained(path)
        tok.padding_side = "left"
        if tok.pad_token is None:
            tok.pad_token = tok.eos_token
        log("tokenizer loaded", s=round(time.time() - t0, 1), cls=type(tok).__name__)
        new_api = tuple(int(x) for x in transformers.__version__.split(".")[:2]) >= (4, 56)
        log("loading weights", dtype="float16", device_map="auto")
        model = AutoModelForCausalLM.from_pretrained(path, device_map="auto",
                                                     **{"dtype" if new_api else "torch_dtype": torch.float16})
        rec["load_s"] = round(time.time() - t0, 1)
        log("weights loaded", s=rec["load_s"], devices=json.dumps(Counter(str(v) for v in model.hf_device_map.values())),
            gpu=gpu_state())
        eos = model.generation_config.eos_token_id
        eos = set(eos if isinstance(eos, list) else [eos])
        for t in ("<|eot_id|>", "<|im_end|>", "</s>"):
            i = tok.convert_tokens_to_ids(t)
            if isinstance(i, int) and i != tok.unk_token_id:
                eos.add(i)
        texts, roles = zip(*(chat_text(tok, p, m["chat_kwargs"]) for p in PROMPTS))
        rec["system_role"] = roles[0]
        enc = tok(list(texts), return_tensors="pt", padding=True, add_special_tokens=False).to(model.device)
        log("generate start", batch=len(texts), prompt_tokens_max=enc["input_ids"].shape[1], eos=sorted(eos),
            system_role=roles[0])
        torch.manual_seed(0)
        for i in range(n):
            torch.cuda.reset_peak_memory_stats(i)
        t1 = time.time()
        with torch.no_grad():
            out = model.generate(**enc, max_new_tokens=PARAMS["max_tokens"], do_sample=True,
                                 temperature=PARAMS["temperature"], top_p=PARAMS["top_p"],
                                 eos_token_id=sorted(eos), pad_token_id=tok.pad_token_id, streamer=StepLog())
        gen_s = time.time() - t1
        new = out[:, enc["input_ids"].shape[1]:].tolist()
        n_tok, finishes = 0, Counter()
        with open(f"{OUT}/{name}__hf.jsonl", "w") as fh:
            for p, ids in zip(PROMPTS, new):
                stop = next((k for k, x in enumerate(ids) if x in eos), None)
                ids = ids[:stop] if stop is not None else ids
                n_tok += len(ids)
                finishes["stop" if stop is not None else "length"] += 1
                fh.write(json.dumps({"doc_id": p["doc_id"], "raw": tok.decode(ids, skip_special_tokens=True),
                                     "finish": "stop" if stop is not None else "length",
                                     "usage": {"prompt": int(enc["attention_mask"][0].sum()), "completion": len(ids)}}) + "\\n")
        rec.update(path=path, gen_s=round(gen_s, 1), completion_tokens=n_tok, tok_per_s=round(n_tok / gen_s, 1),
                   docs_per_min=round(len(PROMPTS) / gen_s * 60, 2), finish=dict(finishes),
                   peak_mem_gb=[round(torch.cuda.max_memory_allocated(i) / 2**30, 2) for i in range(n)])
        log("generate done", **{k: json.dumps(v) for k, v in rec.items() if k != "path"})
    except Exception as e:
        fail(name, e)
        rec["error"] = repr(e)[:1500]
        rec["traceback"] = traceback.format_exc()[-3000:]
    finally:
        del model
        gc.collect()
        torch.cuda.empty_cache()
    results[name] = rec
    save_probe(results)
stage("done")'''

VLLM_INSTALL = '''stage("vllm_install")
VENV = "/tmp/vllm-env"
t0 = time.time()
important = lambda l: any(w in l for w in ("Resolved", "Prepared", "Installed", " + vllm", " + torch", "rror", "Using CPython"))
rc, lines = run_streamed(f"{sys.executable} -m pip install -q uv && {sys.executable} -m uv venv {VENV} --python {sys.executable} "
                         f"&& {sys.executable} -m uv pip install --python {VENV}/bin/python vllm wrapt",
                         f"{OUT}/pip_install.log", "uv", 1800, env=CLEAN, echo=important)
INSTALL = {"install_s": round(time.time() - t0, 1), "returncode": rc, "tail": lines[-15:]}
v = subprocess.run([f"{VENV}/bin/python", "-c", "import vllm, torch; print(vllm.__version__, torch.__version__, torch.version.cuda)"],
                   capture_output=True, text=True, env=CLEAN)
INSTALL["versions"] = v.stdout.strip() or v.stderr[-1500:]
INFO["vllm_install"] = INSTALL
log("vllm install finished", s=INSTALL["install_s"], rc=rc, versions=INSTALL["versions"])
assert rc == 0 and v.returncode == 0, "vLLM install failed, see pip_install.log"'''

VLLM_WORKER = r'''import json, os, sys, time
def wlog(msg):
    print(f"WORKER {time.strftime('%H:%M:%S')} {msg}", flush=True)
wlog(f"start backend={os.environ.get('VLLM_ATTENTION_BACKEND')}")
import torch
from vllm import LLM, SamplingParams
import vllm
wlog(f"imported vllm {vllm.__version__} torch {torch.__version__}")


def main():  # vLLM starts its engine with spawn: the child re-imports this file, so nothing runs at import
    cfg = json.load(open(sys.argv[1]))
    t0 = time.time()
    llm = LLM(model=cfg["path"], tensor_parallel_size=2, dtype="half", max_model_len=4096, gpu_memory_utilization=0.90,
              enforce_eager=True, disable_custom_all_reduce=True, seed=0)
    load_s = time.time() - t0
    wlog(f"engine ready load_s={load_s:.1f}")
    p = cfg["params"]
    sp = SamplingParams(temperature=p["temperature"], top_p=p["top_p"], max_tokens=p["max_tokens"])
    def conv(q, merged):
        if merged:
            return [{"role": "user", "content": q["system"] + "\n\n" + q["user"]}]
        return [{"role": "system", "content": q["system"]}, {"role": "user", "content": q["user"]}]
    prompts = cfg["prompts"] * cfg["reps"]
    role = "system"
    try:
        llm.chat([conv(prompts[0], False)], SamplingParams(max_tokens=1), chat_template_kwargs=cfg["chat_kwargs"])
    except Exception as e:
        wlog(f"system role rejected ({e!r}); merging system into user")
        role = "merged"
    wlog(f"generate start n={len(prompts)}")
    t1 = time.time()
    outs = llm.chat([conv(q, role == "merged") for q in prompts], sp, chat_template_kwargs=cfg["chat_kwargs"])
    gen_s = time.time() - t1
    n_tok = 0
    with open(cfg["out"], "w") as fh:
        for k, (q, o) in enumerate(zip(prompts, outs)):
            c = o.outputs[0]
            n_tok += len(c.token_ids)
            fh.write(json.dumps({"doc_id": q["doc_id"], "rep": k // len(cfg["prompts"]), "raw": c.text, "finish": c.finish_reason,
                                 "usage": {"prompt": len(o.prompt_token_ids), "completion": len(c.token_ids)}}) + "\n")
    print("RESULT " + json.dumps({"load_s": round(load_s, 1), "gen_s": round(gen_s, 1), "n_requests": len(prompts),
                                  "completion_tokens": n_tok, "tok_per_s": round(n_tok / gen_s, 1),
                                  "docs_per_min": round(len(prompts) / gen_s * 60, 2), "system_role": role}), flush=True)


if __name__ == "__main__":
    main()
'''

VLLM_RUN = '''open("/tmp/vllm_worker.py", "w").write(VLLM_WORKER)
BACKENDS = [None, "TRITON_ATTN", "FLEX_ATTENTION", "XFORMERS"]
results, good_backend = {}, None
for name, m in MODELS.items():
    stage(f"vllm:{name}")
    rec = {"engine": "vllm", "attempts": []}
    try:
        path = fetch_model(name)
    except Exception as e:
        fail(name, e)
        rec["error"] = repr(e)
        results[name] = rec
        save_probe(results)
        continue
    cfg = {"path": path, "params": PARAMS, "chat_kwargs": m["chat_kwargs"], "prompts": PROMPTS, "reps": REPS,
           "out": f"{OUT}/{name}__vllm.jsonl"}
    json.dump(cfg, open("/tmp/vllm_cfg.json", "w"))
    for be in ([good_backend] if good_backend is not None else BACKENDS):
        env = {**CLEAN, "NCCL_P2P_DISABLE": "1", "NCCL_DEBUG": "INFO", "VLLM_WORKER_MULTIPROC_METHOD": "spawn",
               "VLLM_LOGGING_LEVEL": "INFO", "PYTHONUNBUFFERED": "1"}
        env.pop("VLLM_ATTENTION_BACKEND", None)
        if be:
            env["VLLM_ATTENTION_BACKEND"] = be
        log("attempt start", backend=be, path=path, timeout_s=WORKER_TIMEOUT_S)
        t0 = time.time()
        rc, lines = run_streamed([f"{VENV}/bin/python", "/tmp/vllm_worker.py", "/tmp/vllm_cfg.json"],
                                 f"{OUT}/vllm__{name}__{be}.log", f"vllm:{be}", WORKER_TIMEOUT_S, env=env)
        line = next((l for l in lines if l.startswith("RESULT ")), None)
        att = {"backend": be, "returncode": rc, "wall_s": round(time.time() - t0, 1)}
        log("attempt end", backend=be, rc=rc, wall_s=att["wall_s"], ok=bool(line))
        if line:
            rec.update(json.loads(line[7:]), backend=be, path=path)
            rec["attempts"].append(att)
            good_backend = be if good_backend is None else good_backend
            break
        att["log_tail"] = lines[-40:]
        rec["attempts"].append(att)
        if rc == "timeout":  # a hang is not backend-specific; do not spend the timeout per backend
            log("hang -> stop trying backends for this model")
            break
    results[name] = rec
    log("model result", **{k: json.dumps(v) for k, v in rec.items() if k != "attempts"})
    save_probe(results)
stage("done")'''

LLAMACPP = '''stage("llamacpp_build")
import concurrent.futures as cf, urllib.request
LLAMA = "/tmp/llama.cpp"
try:
    nvcc = shutil.which("nvcc") or next(iter(sorted(glob.glob("/usr/local/cuda*/bin/nvcc"))), None)
    log("toolchain", nvcc=nvcc, cmake=shutil.which("cmake"), git=shutil.which("git"))
    t0 = time.time()
    rc, _ = run_streamed(f"git clone --depth 1 https://github.com/ggml-org/llama.cpp {LLAMA} && "
                         f"cmake -S {LLAMA} -B {LLAMA}/build -DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=75 -DLLAMA_CURL=OFF -DGGML_CUDA_NO_VMM=ON "
                         f"-DCMAKE_BUILD_TYPE=Release -DCMAKE_CUDA_COMPILER={nvcc} && "
                         f"cmake --build {LLAMA}/build -j4 --target llama-server",
                         f"{OUT}/llamacpp_build.log", "build", 3000, env=CLEAN,
                         echo=lambda l: any(w in l for w in ("error", "Error", "Built target", "CUDA Toolkit", "Linking")))
    log("build finished", rc=rc, s=round(time.time() - t0, 1))
    assert rc == 0, "llama.cpp build failed, see llamacpp_build.log"
    stage("llamacpp_run")
    import huggingface_hub
    t0 = time.time()
    gguf = huggingface_hub.hf_hub_download(GGUF[0], GGUF[1], local_dir="/tmp/models/gguf")
    log("gguf downloaded", s=round(time.time() - t0, 1), GB=round(os.path.getsize(gguf) / 2**30, 2))
    srv_log = open(f"{OUT}/llama_server.log", "w")
    srv = subprocess.Popen([f"{LLAMA}/build/bin/llama-server", "-m", gguf, "-ngl", "99", "-dev", "CUDA0",
                            "-c", str(8 * 8192), "-np", "8", "--jinja", "--host", "127.0.0.1", "--port", "8080"],
                           stdout=srv_log, stderr=subprocess.STDOUT, env=CLEAN, start_new_session=True)
    t0 = time.time()
    while time.time() - t0 < 900:
        try:
            if json.loads(urllib.request.urlopen("http://127.0.0.1:8080/health", timeout=5).read()).get("status") == "ok":
                break
        except Exception:
            pass
        assert srv.poll() is None, "llama-server exited, see llama_server.log"
        time.sleep(3)
    log("server ready", load_s=round(time.time() - t0, 1), gpu=gpu_state())
    def ask(q):
        body = {"messages": [{"role": "system", "content": q["system"]}, {"role": "user", "content": q["user"]}],
                "temperature": PARAMS["temperature"], "top_p": PARAMS["top_p"], "max_tokens": 4096,
                "chat_template_kwargs": {"reasoning_effort": "low"}}
        t = time.time()
        req = urllib.request.Request("http://127.0.0.1:8080/v1/chat/completions", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
        r = json.loads(urllib.request.urlopen(req, timeout=1800).read())
        m = r["choices"][0]
        return {"doc_id": q["doc_id"], "raw": m["message"].get("content") or "",
                "reasoning_chars": len(m["message"].get("reasoning_content") or ""), "finish": m.get("finish_reason"),
                "usage": r.get("usage"), "latency_s": round(time.time() - t, 2)}
    t1 = time.time()
    with cf.ThreadPoolExecutor(8) as ex, open(f"{OUT}/gpt-oss-20b__llamacpp.jsonl", "w") as fh:
        n_tok = 0
        for k, rec in enumerate(ex.map(ask, PROMPTS), 1):
            fh.write(json.dumps(rec) + "\\n")
            n_tok += (rec["usage"] or {}).get("completion_tokens", 0)
            log("doc done", k=k, doc=rec["doc_id"], finish=rec["finish"], latency_s=rec["latency_s"], usage=json.dumps(rec["usage"]))
    gen_s = time.time() - t1
    INFO["llamacpp"] = r = {"gen_s": round(gen_s, 1), "completion_tokens": n_tok, "tok_per_s": round(n_tok / gen_s, 1),
                            "docs_per_min": round(len(PROMPTS) / gen_s * 60, 2)}
    log("llama.cpp result", **r)
    os.killpg(srv.pid, signal.SIGKILL)
except Exception as e:
    fail("llama.cpp", e)
json.dump({"info": INFO}, open(f"{OUT}/probe.json", "w"), indent=2)'''


def prompts(n: int, corpus: Path = ROOT / "data/corpus/docs.jsonl") -> list[dict]:
    docs = [json.loads(line) for line in corpus.open()][:n]
    out = []
    for d in docs:
        template, _ = sanitize(d["text"], d["pii"])
        system, user = build_messages(template)
        out.append({"doc_id": d["doc_id"], "system": system, "user": user})
    return out


def build(engine: str, owner: str, n: int, reps: int, out: Path, models: list[str], corpus: Path) -> None:
    sel = {k: MODELS[k] for k in (["gpt-oss-20b"] if engine == "gptoss" else models)}
    head = (f"PROMPTS_JSON = {json.dumps(json.dumps(prompts(n, corpus)))}\nMODELS_JSON = {json.dumps(json.dumps(sel))}\n"
            f"GGUF = {MODELS['gpt-oss-20b']['gguf']!r}\n"
            f"HF_ALLOW = {HF_ALLOW!r}\n"
            f"PARAMS_JSON = {json.dumps(json.dumps(PARAMS))}\nPROMPT_VERSION = {PROMPT_VERSION!r}\nREPS = {reps}\n"
            f"WORKER_TIMEOUT_S = {WORKER_TIMEOUT_S}\n")
    cells = [LOG, ENV] + {
        "boot": [],
        "mount": [MOUNT],
        "fetch": [f"KAGGLE_SRC = {MODELS['llama-3-8b-instruct']['kaggle']!r}\nHF_REPO = 'Qwen/Qwen3-8B'\n" + FETCH],
        "hf": [head + PROMPTS_CELL, HF],
        "vllm": [head + PROMPTS_CELL, VLLM_INSTALL, f"VLLM_WORKER = {VLLM_WORKER!r}\n" + VLLM_RUN],
        # llama.cpp only: vLLM refuses gpt_oss_mxfp4 below compute capability 8.0 (probe 2026-10-21)
        "gptoss": [head + PROMPTS_CELL, LLAMACPP],
    }[engine]
    sources = {"mount": [MODELS["qwen3-8b"]["kaggle"]], "fetch": [MODELS["llama-3-8b-instruct"]["kaggle"]]}.get(engine, [])
    nb = nbformat.v4.new_notebook()
    nb.cells = [nbformat.v4.new_code_cell(c) for c in cells]
    nb.metadata.update({
        "kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
        "language_info": {"name": "python", "version": "3.12"},
        "kaggle": {"accelerator": "nvidiaTeslaT4", "isGpuEnabled": True, "isInternetEnabled": True,
                   "language": "python", "sourceType": "notebook"},
    })
    out.mkdir(parents=True, exist_ok=True)
    nbformat.write(nb, out / "notebook.ipynb")
    (out / "kernel-metadata.json").write_text(json.dumps({
        "id": f"{owner}/rcd-llm-probe-{engine}", "title": f"rcd-llm-probe-{engine}", "code_file": "notebook.ipynb",
        "language": "python", "kernel_type": "notebook", "is_private": True, "enable_gpu": True,
        "enable_internet": True, "machine_shape": "NvidiaTeslaT4", "docker_image": DOCKER_IMAGE,
        "dataset_sources": [], "kernel_sources": [], "competition_sources": [],
        "model_sources": sources,
    }, indent=2))
    print(f"wrote {out}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--owner", required=True)
    ap.add_argument("--n", type=int, default=10, help="corpus documents per model")
    ap.add_argument("--vllm-reps", type=int, default=6, help="vLLM: repeat the prompts to measure batched throughput")
    ap.add_argument("--out", type=Path, default=ROOT / "kaggle/build")
    ap.add_argument("--engines", nargs="+", choices=["boot", "mount", "fetch", "hf", "vllm", "gptoss"], default=["hf", "vllm"])
    ap.add_argument("--corpus", type=Path, default=ROOT / "data/corpus/docs.jsonl")
    ap.add_argument("--models", nargs="+", choices=sorted(MODELS), default=list(MODELS))
    a = ap.parse_args()
    for e in a.engines:
        build(e, a.owner, a.n, a.vllm_reps if e == "vllm" else 1, a.out / f"probe-{e}", a.models, a.corpus)


if __name__ == "__main__":
    main()
