"""Generate the shared Gemini field outputs; resume by run/doc ID, rotate authorized keys on quota."""
import argparse
from dataclasses import asdict
from datetime import datetime, timedelta
import hashlib
import json
import os
from pathlib import Path
import time
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from google import genai
from google.genai import types

from rcd.honeydata.processing import field_messages, render_fields
from rcd.honeydata.providers import GenParams
from rcd.honeydata.sanitize import sanitize

ROOT = Path(__file__).resolve().parents[2]
MODEL = "gemini-3.5-flash-lite"
PARAMS = GenParams(.7, .95, 4096)
PRIVATE_KEYS = Path.home() / ".config/rcd/credentials/gemini-extra-keys.json"


def completed(path):
    """Schema failures remain valid inference outcomes; only API failures need another call."""
    records = {}
    if path.exists():
        for row in map(json.loads, path.open()):
            if row.get("raw") is not None and not row.get("api_error"):
                records[row["doc_id"]] = row
    return records


def quota_details(error):
    """Extract quota limits only; never serialize an SDK exception or its credential-bearing request."""
    body = getattr(error, "details", {})
    body = body.get("error", body) if isinstance(body, dict) else {}
    violations, retry = [], 60.0
    for item in body.get("details", []):
        for v in item.get("violations", []):
            violations.append({k: v[k] for k in ("quotaMetric", "quotaId", "quotaValue") if k in v})
        if item.get("retryDelay"):
            try:
                retry = float(str(item["retryDelay"]).removesuffix("s")) + 1
            except ValueError:
                pass
    words = json.dumps(violations).lower()
    return {"code": getattr(error, "code", None), "violations": violations,
            "daily": any(w in words for w in ("perday", "per_day", "per day")), "retry_s": retry}


def next_reset(now):
    pacific = datetime.fromtimestamp(now, ZoneInfo("America/Los_Angeles"))
    tomorrow = pacific.date() + timedelta(days=1)
    return datetime.combine(tomorrow, datetime.min.time(), pacific.tzinfo).timestamp() + 60


def record_response(doc, run, raw, usage, finish, model_version, alias, prompt_sha):
    template, mapping = sanitize(doc["text"], doc["pii"])
    output, error = None, None
    try:
        output = render_fields(raw, template, mapping)
    except (ValueError, TypeError):
        error = "strict_field_schema_failed; raw retained for frozen repair_fields"
    return {"doc_id": doc["doc_id"], "run": run, "provider": f"gemini:{MODEL}",
            "prompt_version": "v2-fields-json", "params": asdict(PARAMS), "key_alias": alias,
            "created_at": datetime.now().astimezone().isoformat(), "prompt_sha256": prompt_sha,
            "output": output, "raw": raw, "usage": usage, "finish": finish,
            "model_version": model_version, "error": error, "api_error": None}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    os.nice(19)
    os.sched_setaffinity(0, set(os.sched_getaffinity(0)) - set(range(2, 8)))
    load_dotenv(ROOT / ".env")
    keys = list(dict.fromkeys(([os.environ["GEMINI_API_KEY"]] if os.environ.get("GEMINI_API_KEY") else []) +
                             (json.loads(PRIVATE_KEYS.read_text()) if PRIVATE_KEYS.exists() else [])))
    if not keys:
        raise RuntimeError("No private Gemini credentials available")
    root = ROOT / args.out
    root.mkdir(parents=True, exist_ok=True)
    corpus = ROOT / "data/corpus/docs_v2.jsonl"
    docs = {d["doc_id"]: d for d in map(json.loads, corpus.open())}
    assert len(docs) == 1000
    paths = [Path(__file__), corpus, *[ROOT / "rcd/honeydata" / f for f in
             ("processing.py", "prompts.py", "sanitize.py", "providers.py", "entity_repair.py", "format_repair.py", "evaluate.py", "metrics.py")]]
    hashes = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    old = json.loads((ROOT / "results/official/exp3/fields_sentence_style/experiment.json").read_text())
    assert hashes["data/corpus/docs_v2.jsonl"] == old["corpus_sha256"]
    for p, expected in old["code_sha256"].items():
        if p in hashes:
            assert hashes[p] == expected, f"Historical method source changed: {p}"
    manifest = {"model": MODEL, "params": asdict(PARAMS), "prompt_version": "v2-fields-json",
                "runs": [1, 2], "docs_per_run": 1000, "source_hashes": hashes,
                "method": "Shared field JSON for hybrid/typed/entity/canonical/full(P5); no schema retry or model substitution",
                "sampling_seed": "Gemini baseline API does not set a sampling seed; unchanged",
                "request_rpm_global": 14, "maximum_wall_hours": 72}
    if (root / "manifest.json").exists():
        assert json.loads((root / "manifest.json").read_text()) == manifest, "Frozen Gemini manifest changed"
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    for p in paths:
        if p == corpus:
            continue
        frozen = root / "source" / p.relative_to(ROOT)
        frozen.parent.mkdir(parents=True, exist_ok=True)
        frozen.write_bytes(p.read_bytes())
    outputs = {r: root / f"raw/run{r}/generations/gemini__{MODEL}__fields-json.jsonl" for r in (1, 2)}
    done = {r: completed(p) for r, p in outputs.items()}
    assert all(set(d) <= set(docs) for d in done.values())
    tasks = [(r, key) for key in sorted(docs) for r in (1, 2) if key not in done[r]]
    clients = [genai.Client(api_key=k, http_options={"timeout": 120000}) for k in keys]
    aliases = [f"key{i}" for i in range(len(keys))]
    state_path = root / "key_state.json"
    state = json.loads(state_path.read_text()) if state_path.exists() else {}
    ready = [state.get(a, {}).get("ready_at", 0) for a in aliases]
    disabled = {i for i, a in enumerate(aliases) if state.get(a, {}).get("disabled", False)}
    deadline, last_request, cursor = time.monotonic() + 72 * 3600, 0, 0
    config = types.GenerateContentConfig(temperature=PARAMS.temperature, top_p=PARAMS.top_p,
                                         max_output_tokens=PARAMS.max_tokens)
    print(f"GEMINI_FIELDS_START keys={len(keys)} preserved={sum(map(len, done.values()))} missing={len(tasks)}", flush=True)
    for run, key in tasks:
        if any(hashlib.sha256(p.read_bytes()).hexdigest() != hashes[str(p.relative_to(ROOT))] for p in paths if p != corpus):
            raise RuntimeError("Frozen method source changed; preserve outputs, audit before resuming")
        template, mapping = sanitize(docs[key]["text"], docs[key]["pii"])
        system, user = field_messages(template, mapping)
        config.system_instruction = system
        prompt_sha = hashlib.sha256(json.dumps([system, user], ensure_ascii=False).encode()).hexdigest()
        failures = 0
        while True:
            if time.monotonic() >= deadline:
                raise RuntimeError("Gemini wall budget reached; outputs preserved for resume")
            available = [i for i in range(len(keys)) if i not in disabled and ready[i] <= time.time()]
            if not available:
                if len(disabled) == len(keys):
                    raise RuntimeError("All authorized keys rejected; see sanitized key_state.json")
                time.sleep(min(60, max(1, min(v for i, v in enumerate(ready) if i not in disabled) - time.time())))
                continue
            i = next((v for v in available if v >= cursor), available[0])
            cursor = (i + 1) % len(keys)
            time.sleep(max(0, 60 / 14 - (time.monotonic() - last_request)))
            last_request = time.monotonic()
            try:
                response = clients[i].models.generate_content(model=MODEL, contents=user, config=config)
            except Exception as error:
                info = quota_details(error)
                code = info["code"]
                if code == 429:
                    ready[i] = next_reset(time.time()) if info["daily"] else time.time() + info["retry_s"]
                elif code in (400, 401, 403, 404):
                    disabled.add(i)
                else:
                    failures += 1
                    ready[i] = time.time() + min(120, 5 * 2 ** failures)
                state[aliases[i]] = {**info, "disabled": i in disabled, "ready_at": ready[i],
                                     "last_error_type": type(error).__name__}
                state_path.write_text(json.dumps(state, indent=2) + "\n")
                print(f"GEMINI_KEY_EVENT {aliases[i]} code={code} daily={info['daily']}", flush=True)
                if failures >= 6:
                    raise RuntimeError(f"Transport repeatedly failed for run{run}/{key}; safe resume available") from None
                continue
            usage = response.usage_metadata
            rec = record_response(docs[key], run, response.text or "", {
                "prompt": usage.prompt_token_count if usage else None,
                "completion": usage.candidates_token_count if usage else None},
                response.candidates[0].finish_reason.name if response.candidates and response.candidates[0].finish_reason else "",
                getattr(response, "model_version", None), aliases[i], prompt_sha)
            rec["latency_s"] = round(time.monotonic() - last_request, 3)
            outputs[run].parent.mkdir(parents=True, exist_ok=True)
            with outputs[run].open("a") as fh:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                fh.flush(); os.fsync(fh.fileno())
            done[run][key] = rec
            total = sum(map(len, done.values()))
            progress = {"complete": total, "planned": 2000, "per_run": {str(r): len(d) for r, d in done.items()},
                        "last_doc": key, "last_run": run, "last_key_alias": aliases[i],
                        "last_model_version": rec["model_version"], "updated_at": rec["created_at"]}
            (root / "progress.json").write_text(json.dumps(progress, indent=2) + "\n")
            if total <= 2 or total % 25 == 0:
                print(f"GEMINI_PROGRESS {total}/2000 {aliases[i]} strict_ok={rec['error'] is None}", flush=True)
            break
    assert all(set(d) == set(docs) for d in done.values())
    print("GEMINI_FIELDS_COMPLETE", flush=True)


if __name__ == "__main__":
    main()
