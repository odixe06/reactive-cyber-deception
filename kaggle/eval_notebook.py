"""Exp3 scoring (FC/CC/SS, rcd.honeydata.evaluate) on a Kaggle T4: BERT on the local CPU takes ~2 h per v2
file and disturbs the network campaign. Each run scores on its own GPU; the notebook stops itself past its
budget (GUARD, kaggle-notebook skill).

    python kaggle/eval_notebook.py --owner <user> --runs 1 2 --models baseline__faker kaggle-vllm__llama-3-8b-instruct
    kaggle datasets create -p kaggle/build/exp3-eval/dataset      (as <owner>; later: datasets version -m ...)
    kaggle kernels push -p kaggle/build/exp3-eval/kernel           (as <owner>)
    # after COMPLETE, pull the output, then copy run<k>/{summary.json,metrics/} into results/official/exp3/v2/run<k>/
    python kaggle/eval_notebook.py --import-dir <pulled dir>
"""
from __future__ import annotations

import argparse
import io
import json
import shutil
import sys
import tarfile
from pathlib import Path

import nbformat

from probe_notebook import DOCKER_IMAGE, ENV, GUARD, LOG

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rcd.honeydata.generate import load_corpus, load_done

DATASET_SLUG = "rcd-exp3-eval-v2"
SLUG = "rcd-exp3-eval"
BUDGET_MIN = 20   # 2026-10-22: two files per run (75k distinct sentences x 2 encoders) scored in 6.5 min

EVAL = '''stage("eval")
import importlib.util, tarfile
tars = [t for t in glob.glob("/kaggle/input/**/bundle.tar.gz", recursive=True) if os.path.isfile(t)]
if tars:
    tarfile.open(tars[0]).extractall("/tmp/bundle")
hits = glob.glob("/tmp/bundle/**/rcd/honeydata/evaluate.py", recursive=True) or \\
    glob.glob("/kaggle/input/**/rcd/honeydata/evaluate.py", recursive=True)   # Kaggle may unpack the archive
SRC = hits[0].rsplit("/rcd/", 1)[0]
log("bundle", root=SRC, gens=json.dumps(sorted(glob.glob(f"{SRC}/run*/generations/*.jsonl"))))
if importlib.util.find_spec("dotenv") is None:   # rcd.honeydata.generate imports it
    run_streamed([sys.executable, "-m", "pip", "install", "-q", "python-dotenv"], f"{OUT}/pip_install.log", "pip", 300)

def score(i, run):
    env = {**os.environ, "CUDA_VISIBLE_DEVICES": str(i % 2), "PYTHONPATH": SRC + ":" + os.environ.get("PYTHONPATH", "")}
    rc, _ = run_streamed([sys.executable, "-m", "rcd.honeydata.evaluate", "--corpus", f"{SRC}/corpus/docs_v2.jsonl",
                          "--gen-dir", f"{SRC}/run{run}/generations", "--out-dir", f"{OUT}/run{run}",
                          "--require", str(REQUIRE)],
                         f"{OUT}/eval_run{run}.log", f"run{run}", max(60, DEADLINE - time.time()), env=env)
    log("scored", run=run, rc=rc, ok=os.path.exists(f"{OUT}/run{run}/summary.json"))

progress()
threads = [threading.Thread(target=score, args=(i, run)) for i, run in enumerate(RUNS)]
for t in threads:
    t.start()
for t in threads:
    t.join()
stage("done")'''


def build(owner: str, runs: list[int], models: list[str], corpus: Path, results: Path, out: Path, budget: int,
          slug: str = SLUG, dataset_slug: str = DATASET_SLUG, require: int = 1000) -> None:
    expected = {d["doc_id"] for d in load_corpus(corpus)}
    if len(expected) != require:
        raise ValueError(f"Exp3 corpus must contain {require} distinct documents")
    ds = out / "dataset"
    ds.mkdir(parents=True, exist_ok=True)
    with tarfile.open(ds / "bundle.tar.gz", "w:gz") as tar:
        for f in sorted((ROOT / "rcd").glob("__init__.py")) + sorted((ROOT / "rcd/honeydata").glob("*.py")):
            tar.add(f, f"rcd/{f.relative_to(ROOT / 'rcd')}")
        tar.add(corpus, "corpus/docs_v2.jsonl")
        for run in runs:
            for m in models:
                g = results / f"run{run}" / "generations" / f"{m}.jsonl"
                records = load_done(g)
                if set(records) != expected:
                    raise ValueError(f"{g}: successful document IDs must match corpus; "
                                     f"missing={len(expected - set(records))}, extra={len(set(records) - expected)}")
                data = "".join(json.dumps(records[k], ensure_ascii=False) + "\n" for k in sorted(records)).encode()
                member = tarfile.TarInfo(f"run{run}/generations/{g.name}")
                member.size = len(data)
                tar.addfile(member, io.BytesIO(data))
    (ds / "dataset-metadata.json").write_text(json.dumps(
        {"title": dataset_slug, "id": f"{owner}/{dataset_slug}", "licenses": [{"name": "other"}]}, indent=2))
    head = f"RUNS = {runs!r}\nREQUIRE = {require}\n"
    cells = (LOG, f"BUDGET_S = {budget * 60}\nSTALL_S = 1200\n" + GUARD, ENV, head + EVAL)
    nb = nbformat.v4.new_notebook()
    nb.cells = [nbformat.v4.new_code_cell(c) for c in cells]
    nb.metadata.update({
        "kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
        "language_info": {"name": "python", "version": "3.12"},
        "kaggle": {"accelerator": "nvidiaTeslaT4", "isGpuEnabled": True, "isInternetEnabled": True,
                   "language": "python", "sourceType": "notebook"},
    })
    k = out / "kernel"
    k.mkdir(parents=True, exist_ok=True)
    nbformat.write(nb, k / "notebook.ipynb")
    if slug == dataset_slug:
        slug += "-scoring"
    (k / "kernel-metadata.json").write_text(json.dumps({
        "id": f"{owner}/{slug}", "title": slug, "code_file": "notebook.ipynb",
        "language": "python", "kernel_type": "notebook", "is_private": True, "enable_gpu": True,
        "enable_internet": True, "machine_shape": "NvidiaTeslaT4", "docker_image": DOCKER_IMAGE,
        "dataset_sources": [f"{owner}/{dataset_slug}"], "kernel_sources": [], "competition_sources": [],
        "model_sources": [],
    }, indent=2))
    print(f"wrote {ds} ({len(runs)} runs x {len(models)} files) and {k}; session budget {budget} min")


def import_outputs(pulled: Path, results: Path) -> None:
    """Kernels may score different models of a run: summary models are merged into the existing summary.json."""
    for s in sorted(pulled.glob("run*/summary.json")):
        dst, new = results / s.parent.name, json.loads(s.read_text())
        old = json.loads((dst / "summary.json").read_text()) if (dst / "summary.json").exists() else {"models": {}}
        new["models"] = {**old["models"], **new["models"]}
        (dst / "summary.json").write_text(json.dumps(new, indent=2))
        shutil.copytree(s.parent / "metrics", dst / "metrics", dirs_exist_ok=True)
        print(f"{s.parent} -> {dst}: {', '.join(new['models'])}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--owner")
    ap.add_argument("--runs", nargs="+", type=int, default=[1, 2])
    ap.add_argument("--models", nargs="+", help="generation file stems, e.g. baseline__faker")
    ap.add_argument("--corpus", type=Path, default=ROOT / "data/corpus/docs_v2.jsonl")
    ap.add_argument("--results", type=Path, default=ROOT / "results/official/exp3/v2")
    ap.add_argument("--out", type=Path, default=ROOT / "kaggle/build/exp3-eval")
    ap.add_argument("--budget-min", type=int, default=BUDGET_MIN)
    ap.add_argument("--slug", default=SLUG)
    ap.add_argument("--dataset-slug", default=DATASET_SLUG)
    ap.add_argument("--require", type=int, default=1000)
    ap.add_argument("--import-dir", type=Path, help="copy a pulled kernel output into --results instead of building")
    a = ap.parse_args()
    if a.import_dir:
        import_outputs(a.import_dir, a.results)
    else:
        build(a.owner, a.runs, a.models, a.corpus, a.results, a.out, a.budget_min,
              a.slug, a.dataset_slug, a.require)


if __name__ == "__main__":
    main()
