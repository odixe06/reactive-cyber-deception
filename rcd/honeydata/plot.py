"""Fig. 6 equivalent: FC / CC / SS per model, next to the values the paper reports.

    python -m rcd.honeydata.plot            # averages results/official/exp3/v2/run*/summary.json -> results/official/exp3/v2/fig6.png
One panel per metric; the paper's models are drawn in neutral ink (reported values, not rerun).
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

from .. import plotstyle

LABELS = {"gemini__gemini-3.5-flash-lite": "Gemini 3.5 Flash-Lite", "groq__openai__gpt-oss-20b": "gpt-oss-20b (Groq)",
          "baseline__faker": "Faker baseline", "kaggle-vllm__llama-3.1-8b": "Llama 3.1 8B",
          "kaggle-vllm__qwen3-8b": "Qwen3 8B", "kaggle-vllm__mistral-7b": "Mistral 7B",
          "kaggle-vllm__llama-3-8b-instruct": "Llama-3-8B-Instruct", "kaggle-llamacpp__gpt-oss-20b": "gpt-oss-20b"}
METRICS = [("FC", "FC", "FC"), ("CC", "CC_bert_text_idx", "CC (BERT, i-th sentence)"),
           ("SS", "SS_doc", "SS (per document)"), ("SS", "SS_corpus", "SS (corpus level)")]


def value(st: dict, key: str) -> float:
    return st[key]["mean"] if isinstance(st[key], dict) else st[key]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--summary", type=Path, nargs="+",
                    default=sorted(Path("results/official/exp3/v2").glob("run*/summary.json")))
    ap.add_argument("--out", type=Path, default=Path("results/official/exp3/v2/fig6.png"))
    ap.add_argument("--title", default="Exp3 honeydata credibility (gray: paper Fig. 6; corpus SS not reported)")
    a = ap.parse_args()
    runs = [json.loads(f.read_text()) for f in a.summary]
    s = runs[0]
    # a model is drawn only when every run has scored it; values are the mean over runs
    ours = [k for k in LABELS if all(k in r["models"] for r in runs)]
    plotstyle.apply()
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, len(METRICS), figsize=(3.4 * len(METRICS), 3.8), sharey=True)
    for ax, (paper_key, key, title) in zip(axes, METRICS):
        names, vals, colors = [], [], []
        for p, v in s["paper"].items():
            names.append(p.replace(" (paper)", "\n(paper)"))
            vals.append(float("nan") if key == "SS_corpus" else v[paper_key])
            colors.append(plotstyle.GRID)
        for i, m in enumerate(ours):
            sts = [r["models"][m] for r in runs]
            count = f"n={sts[0]['n']}; fixed" if m == "baseline__faker" else f"n={len(sts)}x{sts[0]['n']}"
            names.append(f"{LABELS[m]}\n({count})")
            vals.append(sum(value(st, key) for st in sts) / len(sts))
            colors.append(plotstyle.SERIES[i])
        y = range(len(names))
        ax.barh(list(y), vals, height=0.55, color=colors)
        for yi, v in zip(y, vals):
            if math.isfinite(v):
                ax.text(v + 0.01, yi, f"{v:.3f}", va="center", fontsize=7, color=plotstyle.TEXT2)
        ax.set_yticks(list(y), names, fontsize=7)
        ax.invert_yaxis()
        ax.set_xlim(0, 1.12)
        ax.set_title(title, loc="left")
        ax.grid(axis="y", visible=False)
    fig.suptitle(a.title, x=0.01, ha="left",
                 fontsize=10, color=plotstyle.TEXT)
    fig.tight_layout()
    fig.savefig(a.out, dpi=150)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
