"""Feasibility probe: can Kaggle 2xT4 host the self-hosted Exp3 models? (docs/llm-hosting.md §2)

Builds two notebooks that run in parallel (at most 2 batch GPU sessions per account):
    hf    transformers fp16, layers split over both T4 (device_map="auto")
    vllm  vLLM installed in its own venv (the image's torch is left alone), tensor parallel 2;
          attention backends are tried in order until one loads on sm_75
Each loads Llama-3-8B-Instruct, Qwen3-8B and Mistral-7B-Instruct from Kaggle Models and generates
the first N corpus documents with the Exp3 prompt (v1-faithful). Output /kaggle/working/:
probe.json (versions, load/generate time, throughput, GPU memory, errors) + <model>.jsonl (raw).

    python kaggle/probe_notebook.py --owner <kaggle-user> --n 10
    kaggle kernels push -p kaggle/build/probe-hf      (authenticated as <owner>)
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
MODELS = {  # name -> Kaggle Models handle, path fragments that identify its mount, chat template kwargs
    "llama-3-8b-instruct": {"src": "metaresearch/llama-3/transformers/8b-chat-hf/1", "match": ["llama-3", "8b-chat-hf"],
                            "chat_kwargs": {}},
    "qwen3-8b": {"src": "qwen-lm/qwen-3/transformers/8b/1", "match": ["qwen-3", "/8b/"],
                 "chat_kwargs": {"enable_thinking": False}},
    "mistral-7b-instruct-v0.1": {"src": "mistral-ai/mistral/pytorch/7b-instruct-v0.1-hf/1",
                                 "match": ["mistral", "7b-instruct-v0.1-hf"], "chat_kwargs": {}},
}
PARAMS = {"temperature": 0.7, "top_p": 0.95, "max_tokens": 2048}   # same as the API runs (deviations H9)

COMMON = '''import gc, glob, json, os, platform, subprocess, sys, time, traceback
import torch
n = torch.cuda.device_count()
INFO = {"python": platform.python_version(), "torch": torch.__version__,
        "gpus": [f"{torch.cuda.get_device_name(i)} sm_{''.join(map(str, torch.cuda.get_device_capability(i)))}" for i in range(n)]}
INFO["driver"] = subprocess.run("nvidia-smi --query-gpu=driver_version --format=csv,noheader", shell=True,
                                capture_output=True, text=True).stdout.split()[:1]
print(INFO)
assert n == 2 and all(torch.cuda.get_device_capability(i) == (7, 5) for i in range(n)), f"need 2x T4, got {n}"
PROMPTS = json.loads(PROMPTS_JSON)
MODELS = json.loads(MODELS_JSON)
PARAMS = json.loads(PARAMS_JSON)
OUT = "/kaggle/working"
CONFIGS = sorted(glob.glob("/kaggle/input/**/config.json", recursive=True))
print("\\n".join(CONFIGS))

def find_model(match):
    hits = sorted({os.path.dirname(c) for c in CONFIGS if all(m in c for m in match)})
    if len(hits) != 1:
        raise RuntimeError(f"model mount for {match}: {hits or 'not found (gated model without consent?)'}")
    return hits[0]

def save_probe(results):
    json.dump({"info": INFO, "prompt_version": PROMPT_VERSION, "params": PARAMS, "n_prompts": len(PROMPTS),
               "results": results}, open(f"{OUT}/probe.json", "w"), indent=2)'''

HF = '''from transformers import AutoModelForCausalLM, AutoTokenizer
import transformers
INFO["transformers"] = transformers.__version__

def chat_text(tok, p, kw):
    msgs = [{"role": "system", "content": p["system"]}, {"role": "user", "content": p["user"]}]
    try:
        return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, **kw), "system"
    except Exception:  # templates without a system role (Mistral v0.1)
        msgs = [{"role": "user", "content": p["system"] + "\\n\\n" + p["user"]}]
        return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, **kw), "merged"

results = {}
for name, m in MODELS.items():
    rec, model = {"engine": "hf"}, None
    try:
        path = find_model(m["match"])
        t0 = time.time()
        tok = AutoTokenizer.from_pretrained(path)
        tok.padding_side = "left"
        if tok.pad_token is None:
            tok.pad_token = tok.eos_token
        new_api = tuple(int(x) for x in transformers.__version__.split(".")[:2]) >= (4, 56)
        model = AutoModelForCausalLM.from_pretrained(path, device_map="auto",
                                                     **{"dtype" if new_api else "torch_dtype": torch.float16})
        rec["load_s"] = round(time.time() - t0, 1)
        eos = model.generation_config.eos_token_id
        eos = set(eos if isinstance(eos, list) else [eos])
        for t in ("<|eot_id|>", "<|im_end|>", "</s>"):
            i = tok.convert_tokens_to_ids(t)
            if isinstance(i, int) and i != tok.unk_token_id:
                eos.add(i)
        texts, roles = zip(*(chat_text(tok, p, m["chat_kwargs"]) for p in PROMPTS))
        rec["system_role"] = roles[0]
        enc = tok(list(texts), return_tensors="pt", padding=True, add_special_tokens=False).to(model.device)
        torch.manual_seed(0)
        for i in range(n):
            torch.cuda.reset_peak_memory_stats(i)
        t1 = time.time()
        with torch.no_grad():
            out = model.generate(**enc, max_new_tokens=PARAMS["max_tokens"], do_sample=True,
                                 temperature=PARAMS["temperature"], top_p=PARAMS["top_p"],
                                 eos_token_id=sorted(eos), pad_token_id=tok.pad_token_id)
        gen_s = time.time() - t1
        new = out[:, enc["input_ids"].shape[1]:].tolist()
        n_tok = 0
        with open(f"{OUT}/{name}__hf.jsonl", "w") as fh:
            for p, ids in zip(PROMPTS, new):
                stop = next((k for k, x in enumerate(ids) if x in eos), None)
                ids = ids[:stop] if stop is not None else ids
                n_tok += len(ids)
                fh.write(json.dumps({"doc_id": p["doc_id"], "raw": tok.decode(ids, skip_special_tokens=True),
                                     "finish": "stop" if stop is not None else "length",
                                     "usage": {"prompt": int(enc["attention_mask"][0].sum()), "completion": len(ids)}}) + "\\n")
        rec.update(path=path, gen_s=round(gen_s, 1), completion_tokens=n_tok, tok_per_s=round(n_tok / gen_s, 1),
                   docs_per_min=round(len(PROMPTS) / gen_s * 60, 2),
                   peak_mem_gb=[round(torch.cuda.max_memory_allocated(i) / 2**30, 2) for i in range(n)])
    except Exception as e:
        rec["error"] = repr(e)[:1500]
        rec["traceback"] = traceback.format_exc()[-3000:]
    finally:
        del model
        gc.collect()
        torch.cuda.empty_cache()
    results[name] = rec
    print(name, json.dumps({k: v for k, v in rec.items() if k != "traceback"}), flush=True)
    save_probe(results)'''

VLLM_INSTALL = '''t0 = time.time()
VENV = "/tmp/vllm-env"
r = subprocess.run(f"python -m venv {VENV} && {VENV}/bin/pip install -q -U pip && {VENV}/bin/pip install -q vllm",
                   shell=True, capture_output=True, text=True)
INSTALL = {"install_s": round(time.time() - t0, 1), "returncode": r.returncode, "stderr_tail": r.stderr[-2000:]}
v = subprocess.run([f"{VENV}/bin/python", "-c", "import vllm, torch; print(vllm.__version__, torch.__version__, torch.version.cuda)"],
                   capture_output=True, text=True)
INSTALL["versions"] = v.stdout.strip() or v.stderr[-1500:]
INFO["vllm_install"] = INSTALL
print(INSTALL)'''

VLLM_WORKER = r'''import json, os, sys, time
import torch
from vllm import LLM, SamplingParams
cfg = json.load(open(sys.argv[1]))
t0 = time.time()
llm = LLM(model=cfg["path"], tensor_parallel_size=2, dtype="half", max_model_len=4096, gpu_memory_utilization=0.90,
          enforce_eager=True, disable_custom_all_reduce=True, seed=0)
load_s = time.time() - t0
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
except Exception:
    role = "merged"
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
                              "docs_per_min": round(len(prompts) / gen_s * 60, 2), "system_role": role}))
'''

VLLM_RUN = '''open("/tmp/vllm_worker.py", "w").write(VLLM_WORKER)
BACKENDS = [None, "TRITON_ATTN", "FLEX_ATTENTION", "XFORMERS"]
results, good_backend = {}, None
for name, m in MODELS.items():
    rec = {"engine": "vllm", "attempts": []}
    try:
        path = find_model(m["match"])
    except Exception as e:
        rec["error"] = repr(e)
        results[name] = rec
        save_probe(results)
        continue
    cfg = {"path": path, "params": PARAMS, "chat_kwargs": m["chat_kwargs"], "prompts": PROMPTS, "reps": REPS,
           "out": f"{OUT}/{name}__vllm.jsonl"}
    json.dump(cfg, open("/tmp/vllm_cfg.json", "w"))
    for be in ([good_backend] if good_backend is not None else BACKENDS):
        env = {**os.environ, "NCCL_P2P_DISABLE": "1", "VLLM_WORKER_MULTIPROC_METHOD": "spawn"}
        env.pop("VLLM_ATTENTION_BACKEND", None)
        if be:
            env["VLLM_ATTENTION_BACKEND"] = be
        t0 = time.time()
        try:
            r = subprocess.run([f"{VENV}/bin/python", "/tmp/vllm_worker.py", "/tmp/vllm_cfg.json"], env=env,
                               capture_output=True, text=True, timeout=1500)
            out, rc = r.stdout + r.stderr, r.returncode
        except subprocess.TimeoutExpired as e:
            out, rc = (e.stdout or b"").decode(errors="replace") + (e.stderr or b"").decode(errors="replace"), "timeout"
        line = next((l for l in out.splitlines() if l.startswith("RESULT ")), None)
        att = {"backend": be, "returncode": rc, "wall_s": round(time.time() - t0, 1)}
        if line:
            rec.update(json.loads(line[7:]), backend=be, path=path)
            rec["attempts"].append(att)
            good_backend = be if good_backend is None else good_backend
            break
        att["log_tail"] = out[-2500:]
        rec["attempts"].append(att)
    results[name] = rec
    print(name, json.dumps({k: v for k, v in rec.items() if k != "attempts"}),
          [(a["backend"], a["returncode"]) for a in rec["attempts"]], flush=True)
    save_probe(results)'''


def prompts(n: int) -> list[dict]:
    docs = [json.loads(line) for line in (ROOT / "data/corpus/docs.jsonl").open()][:n]
    out = []
    for d in docs:
        template, _ = sanitize(d["text"], d["pii"])
        system, user = build_messages(template)
        out.append({"doc_id": d["doc_id"], "system": system, "user": user})
    return out


def build(engine: str, owner: str, n: int, reps: int, out: Path) -> None:
    head = (f"PROMPTS_JSON = {json.dumps(json.dumps(prompts(n)))}\nMODELS_JSON = {json.dumps(json.dumps(MODELS))}\n"
            f"PARAMS_JSON = {json.dumps(json.dumps(PARAMS))}\nPROMPT_VERSION = {PROMPT_VERSION!r}\nREPS = {reps}\n")
    cells = [head + COMMON] + ([HF] if engine == "hf" else
                               [VLLM_INSTALL, f"VLLM_WORKER = {VLLM_WORKER!r}\n" + VLLM_RUN])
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
        "model_sources": [m["src"] for m in MODELS.values()],
    }, indent=2))
    print(f"wrote {out}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--owner", required=True)
    ap.add_argument("--n", type=int, default=10, help="corpus documents per model")
    ap.add_argument("--vllm-reps", type=int, default=6, help="vLLM: repeat the prompts to measure batched throughput")
    ap.add_argument("--out", type=Path, default=ROOT / "kaggle/build")
    a = ap.parse_args()
    build("hf", a.owner, a.n, 1, a.out / "probe-hf")
    build("vllm", a.owner, a.n, a.vllm_reps, a.out / "probe-vllm")


if __name__ == "__main__":
    main()
