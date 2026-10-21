"""Generate the Kaggle batch notebook that produces Exp3 honeydata with a self-hosted model (vLLM, 2xT4).

NOT RUN YET (user decision 2026-10-21: find the approach first). See docs/llm-hosting.md.

    python kaggle/gen_batch_notebook.py --owner <kaggle-user> --model qwen3-8b --out kaggle/build/qwen3-8b
Produces <out>/notebook.ipynb + kernel-metadata.json and stages <out>/dataset/ (corpus + prompt code)
for `kaggle datasets create`. Output on Kaggle: /kaggle/working/<slug>.jsonl in the schema of
rcd/honeydata/generate.py, so rcd.honeydata.evaluate scores it unchanged.
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import nbformat

ROOT = Path(__file__).resolve().parents[1]
MODELS = {  # HF ids; Llama/Mistral official repos are gated (HF_TOKEN) -> mirror fallback in docs
    "qwen3-8b": {"hf": "Qwen/Qwen3-8B", "chat_kwargs": {"enable_thinking": False}},
    "llama-3.1-8b": {"hf": "meta-llama/Llama-3.1-8B-Instruct", "chat_kwargs": {}},
    "mistral-7b": {"hf": "mistralai/Mistral-7B-Instruct-v0.3", "chat_kwargs": {}},
}

CELLS = [
    ("code", """import torch, subprocess, sys, json, time, os
n = torch.cuda.device_count()
assert n == 2 and all(torch.cuda.get_device_capability(i) == (7, 5) for i in range(n)), f"need 2xT4, got {n}"
print(torch.__version__, [torch.cuda.get_device_name(i) for i in range(n)])"""),
    ("code", """# install vLLM only if missing; never reinstall torch on the Kaggle GPU image
try:
    import vllm
except ImportError:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "vllm==VLLM_VERSION"], check=True)
    import vllm
print("vllm", vllm.__version__)"""),
    ("code", """sys.path.insert(0, "DATASET_DIR")
from rcd_honeydata.sanitize import sanitize
from rcd_honeydata.prompts import build_messages, clean_output, PROMPT_VERSION
docs = [json.loads(l) for l in open("DATASET_DIR/docs.jsonl")]
msgs = []
for d in docs:
    t, _ = sanitize(d["text"], d["pii"])
    system, user = build_messages(t)
    msgs.append([{"role": "system", "content": system}, {"role": "user", "content": user}])
print(len(msgs), "prompts")"""),
    ("code", """from vllm import LLM, SamplingParams
t0 = time.time()
llm = LLM(model="MODEL_ID", tensor_parallel_size=2, dtype="float16", max_model_len=4096,
          gpu_memory_utilization=0.90, enforce_eager=True, disable_custom_all_reduce=True, seed=0)
load_s = time.time() - t0
sp = SamplingParams(temperature=0.7, top_p=0.95, max_tokens=2048, seed=0)
t1 = time.time()
outs = llm.chat(msgs, sp, chat_template_kwargs=CHAT_KWARGS)
gen_s = time.time() - t1
print(f"load {load_s:.0f} s, generate {gen_s:.0f} s, {len(docs) / gen_s * 60:.1f} docs/min")"""),
    ("code", """with open("/kaggle/working/SLUG.jsonl", "w") as fh:
    for d, o in zip(docs, outs):
        raw = o.outputs[0].text
        fh.write(json.dumps({"doc_id": d["doc_id"], "provider": "kaggle-vllm:MODEL_ID", "prompt_version": PROMPT_VERSION,
                             "params": {"temperature": 0.7, "top_p": 0.95, "max_tokens": 2048},
                             "output": clean_output(raw), "raw": raw, "finish": o.outputs[0].finish_reason,
                             "usage": {"prompt": len(o.prompt_token_ids), "completion": len(o.outputs[0].token_ids)},
                             "error": None, "latency_s": gen_s / len(docs)}) + "\\n")
json.dump({"model": "MODEL_ID", "load_s": load_s, "generate_s": gen_s, "n": len(docs), "vllm": vllm.__version__,
           "torch": torch.__version__}, open("/kaggle/working/run_meta.json", "w"), indent=2)"""),
]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--owner", required=True)
    ap.add_argument("--model", choices=sorted(MODELS), required=True)
    ap.add_argument("--vllm", default="0.11.0", help="pinned vLLM version to install if the image lacks it")
    ap.add_argument("--dataset-slug", default="rcd-exp3-corpus")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    m = MODELS[a.model]
    slug = f"kaggle-vllm__{a.model}"
    ds_dir = f"/kaggle/input/{a.dataset_slug}"
    a.out.mkdir(parents=True, exist_ok=True)
    nb = nbformat.v4.new_notebook()
    for kind, src in CELLS:
        src = (src.replace("VLLM_VERSION", a.vllm).replace("DATASET_DIR", ds_dir).replace("MODEL_ID", m["hf"])
               .replace("CHAT_KWARGS", repr(m["chat_kwargs"])).replace("SLUG", slug))
        nb.cells.append(nbformat.v4.new_code_cell(src))
    nb.metadata.update({
        "kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
        "kaggle": {"accelerator": "nvidiaTeslaT4", "isGpuEnabled": True, "isInternetEnabled": True,
                   "language": "python", "sourceType": "notebook"},
    })
    nbformat.write(nb, a.out / "notebook.ipynb")
    (a.out / "kernel-metadata.json").write_text(json.dumps({
        "id": f"{a.owner}/rcd-exp3-{a.model}", "title": f"rcd-exp3-{a.model}", "code_file": "notebook.ipynb",
        "language": "python", "kernel_type": "notebook", "is_private": True, "enable_gpu": True,
        "enable_internet": True, "machine_shape": "NvidiaTeslaT4",
        "dataset_sources": [f"{a.owner}/{a.dataset_slug}"], "kernel_sources": [], "competition_sources": [],
    }, indent=2))
    ds = a.out / "dataset"
    (ds / "rcd_honeydata").mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / "data/corpus/docs.jsonl", ds / "docs.jsonl")
    for f in ("sanitize.py", "prompts.py"):
        shutil.copy(ROOT / "rcd/honeydata" / f, ds / "rcd_honeydata" / f)
    (ds / "rcd_honeydata" / "__init__.py").write_text("")
    (ds / "dataset-metadata.json").write_text(json.dumps(
        {"title": a.dataset_slug, "id": f"{a.owner}/{a.dataset_slug}", "licenses": [{"name": "CC-BY-4.0"}]}, indent=2))
    print(f"wrote {a.out}/notebook.ipynb, kernel-metadata.json and dataset/ (not pushed)")


if __name__ == "__main__":
    main()
