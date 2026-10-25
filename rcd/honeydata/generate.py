"""Generate honeydata for the corpus with one provider; resumable JSONL output.

Usage:
    python -m rcd.honeydata.generate --provider gemini:gemini-3.5-flash-lite --limit 20
    python -m rcd.honeydata.generate --provider groq:openai/gpt-oss-20b
    python -m rcd.honeydata.generate --provider gemini:gemini-3.5-flash-lite --corpus data/corpus/docs_v2.jsonl \
        --out-dir results/official/exp3/v2/run1/generations --wait-on-quota
Output: <out-dir>/<provider-slug>.jsonl, default results/official/exp3/generations (one record per doc_id; reruns
skip documents already generated without error). --wait-on-quota sleeps through a daily quota
instead of stopping, so one background process finishes a multi-day run.
"""
from __future__ import annotations

import argparse
import json
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict
from pathlib import Path

from dotenv import load_dotenv

from .prompts import PROMPT_VERSION
from .providers import GenParams, QuotaExhausted, make_provider
from .sanitize import sanitize

GEN_DIR = Path("results/official/exp3/generations")


def slug(spec: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "__", spec)


def load_corpus(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.open()]


def load_done(out: Path) -> dict[str, dict]:
    done = {}
    if out.exists():
        for line in out.open():
            r = json.loads(line)
            if not r.get("error") and r.get("output") is not None:
                done[r["doc_id"]] = r
    return done


def run(spec: str, corpus: Path, out: Path, limit: int | None, workers: int,
        params: GenParams, rpm: int | None, tpm: int | None, strategy: str = "faithful") -> bool:
    """Generate the missing documents; True when it stopped on a daily quota."""
    provider = make_provider(spec, rpm=rpm, tpm=tpm)
    out.parent.mkdir(parents=True, exist_ok=True)
    docs = load_corpus(corpus)[:limit] if limit else load_corpus(corpus)
    done = load_done(out)
    prompt_version = PROMPT_VERSION if strategy == "faithful" else "v2-fields-json"
    if any(r.get("prompt_version") != prompt_version for r in done.values()):
        raise ValueError("output already contains a different prompt; use a separate trial path")
    todo = [d for d in docs if d["doc_id"] not in done]
    print(f"{spec}: {len(done)} done, {len(todo)} to generate -> {out}", flush=True)
    lock = threading.Lock()
    stop = threading.Event()

    def one(doc):
        if stop.is_set():
            return None
        template, mapping = sanitize(doc["text"], doc["pii"])
        t0 = time.time()
        rec = {"doc_id": doc["doc_id"], "provider": spec, "prompt_version": prompt_version,
               "params": asdict(params), "created_at": time.strftime("%Y-%m-%dT%H:%M:%S")}
        try:
            if strategy == "faithful":
                r = provider.generate_doc(doc, template, mapping, params)
            else:
                from .processing import generate_fields
                r = generate_fields(provider, doc, template, mapping, params)
            rec.update(output=r.text, raw=r.raw, usage=r.usage, finish=r.finish, error=None)
        except QuotaExhausted as e:
            stop.set()
            print(f"  daily quota exhausted, stopping (rerun later to resume): {e}", flush=True)
            return None
        except Exception as e:
            rec.update(output=None, raw=None, error=f"{type(e).__name__}: {str(e)[:500]}")
        rec["latency_s"] = round(time.time() - t0, 3)
        with lock, out.open("a") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return rec

    n_err, t_start = 0, time.time()
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(one, d) for d in todo]
        for i, f in enumerate(as_completed(futs), 1):
            rec = f.result()
            if rec is None:
                continue
            n_err += bool(rec["error"])
            if rec["error"] and n_err <= 5:
                print(f"  error {rec['doc_id']}: {rec['error'][:200]}", flush=True)
            if i % 25 == 0 or i == len(futs):
                el = time.time() - t_start
                print(f"  {i}/{len(futs)} errors={n_err} elapsed={el/60:.1f} min", flush=True)
    return stop.is_set()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--provider", required=True)
    ap.add_argument("--strategy", choices=["faithful", "fields-json"], default="faithful")
    ap.add_argument("--corpus", type=Path, default=Path("data/corpus/docs.jsonl"))
    ap.add_argument("--out", type=Path)
    ap.add_argument("--out-dir", type=Path, default=GEN_DIR)
    ap.add_argument("--wait-on-quota", type=int, nargs="?", const=1800, metavar="SECONDS",
                    help="on a daily quota, sleep this long (default 1800 s) and resume instead of stopping")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--top-p", type=float, default=0.95)
    ap.add_argument("--max-tokens", type=int, default=2048)
    ap.add_argument("--rpm", type=int)
    ap.add_argument("--tpm", type=int)
    args = ap.parse_args()
    load_dotenv(".env")
    suffix = "" if args.strategy == "faithful" else "__fields-json"
    out = args.out or args.out_dir / f"{slug(args.provider)}{suffix}.jsonl"
    params = GenParams(args.temperature, args.top_p, args.max_tokens)
    while run(args.provider, args.corpus, out, args.limit, args.workers, params, args.rpm, args.tpm, args.strategy) \
            and args.wait_on_quota:
        print(f"  sleeping {args.wait_on_quota} s for the quota ({time.strftime('%Y-%m-%d %H:%M')})", flush=True)
        time.sleep(args.wait_on_quota)


if __name__ == "__main__":
    main()
