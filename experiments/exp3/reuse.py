"""Audit existing Exp3 outputs and publish a reference-based official comparison; no inference."""
import argparse
import csv
from collections import defaultdict
from datetime import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import re
import statistics
import time

from rcd.honeydata.sanitize import PLACEHOLDER_RE, sanitize
from rcd.honeydata.entity_repair import valid_field

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    os.nice(19)
    os.sched_setaffinity(0, set(os.sched_getaffinity(0)) - set(range(2, 8)))
    wall, cpu = time.monotonic(), time.process_time()

    def yield_cpu():
        # Limit this IO/JSON audit to 10% of one housekeeping CPU while Exp2 runs.
        time.sleep(max(0, 10 * (time.process_time() - cpu) - (time.monotonic() - wall)))

    hashes = {}

    def sha(path):
        path = Path(path)
        key = str(path.relative_to(ROOT)) if path.is_absolute() else str(path)
        if key not in hashes:
            hashes[key] = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
            yield_cpu()
        return hashes[key]

    spec = json.loads((ROOT / "experiments/exp3/protocol.json").read_text())
    assert sha(spec["corpus"]) == spec["corpus_sha256"]
    docs = {d["doc_id"]: d for d in map(json.loads, (ROOT / spec["corpus"]).open())}
    assert len(docs) == spec["documents_per_run"]
    patterns = {}
    for key, doc in docs.items():
        template, mapping = sanitize(doc["text"], doc["pii"])
        parts, names, last = [], {}, 0
        for match in PLACEHOLDER_RE.finditer(template):
            ph = match.group(0)
            parts.append(re.escape(template[last:match.start()]))
            if ph in names:
                parts.append(f"(?P={names[ph]})")
            else:
                names[ph] = f"f{len(names)}"
                parts.append(f"(?P<{names[ph]}>.*?)")
            last = match.end()
        patterns[key] = (re.compile("".join(parts) + re.escape(template[last:]), re.S), names, mapping)
        yield_cpu()

    def quality(records):
        owners = {k: defaultdict(set) for k in ("PHONE", "EMAIL")}
        entities = {k: defaultdict(set) for k in owners}
        invalid = dict.fromkeys(owners, 0)
        for key, rec in records.items():
            pattern, names, mapping = patterns[key]
            match = pattern.fullmatch(rec["output"])
            assert match is not None, (key, "template/repeated-placeholder mismatch")
            for ph, name in names.items():
                info, value = mapping[ph], match.group(name)
                kind = info["type"]
                if kind not in owners:
                    continue
                if kind == "PHONE":
                    pieces = re.split(r"(?:x|ext\.?|extension)\s*(\d+)\s*$", value, flags=re.I)
                    norm = re.sub(r"\D", "", pieces[0]) + ("x" + pieces[1] if len(pieces) > 1 else "")
                else:
                    norm = value.strip().casefold()
                identity = hashlib.sha256((kind + "\0" + info["value"].replace(".", "")).encode()).hexdigest()
                owners[kind][norm].add(identity)
                entities[kind][identity].add(norm)
                invalid[kind] += valid_field(kind, value) is False
            yield_cpu()
        return {k: {"distinct_normalized": len(owners[k]), "source_entities": len(entities[k]),
                    "collisions": sum(len(v) > 1 for v in owners[k].values()),
                    "inconsistent_entities": sum(len(v) > 1 for v in entities[k].values()),
                    "invalid_fields": invalid[k]} for k in owners}

    selections = [(arm, model, cfg["root"], key + cfg["suffix"])
                  for arm, cfg in spec["arms"].items() for model, key in spec["models"].items()]
    for arm, name in (("control", "faker_control"), ("baseline", "gemini_baseline")):
        cfg = spec[name]
        selections.append((arm, "Faker-style" if arm == "control" else "Gemini-flash-lite", cfg["root"], cfg["key"]))
    runs, quality_rows, scores, output_hashes = [], [], {}, {}
    for arm, model, source, key in selections:
        for run in spec["generation_runs"]:
            base = Path(source) / f"run{run}"
            summary = json.loads((ROOT / base / "summary.json").read_text())
            assert summary["primary"] == {"FC": "FC", "CC": "CC_bert_text_idx", "SS": "SS_doc", "SS_alt": "SS_corpus"}
            gen, metrics = base / "generations" / f"{key}.jsonl", base / "metrics" / f"{key}.csv"
            records, errors = {}, 0
            for rec in map(json.loads, (ROOT / gen).open()):
                assert rec["doc_id"] in docs
                if rec.get("error") or not rec.get("output"):
                    errors += 1
                else:
                    records[rec["doc_id"]] = rec
            values = list(csv.DictReader((ROOT / metrics).open()))
            assert len(values) == len(docs) and {v["doc_id"] for v in values} == set(records) == set(docs)
            row = {"arm": arm, "model": model, "run": run, "n_docs": len(values), "source_root": source,
                   "source_key": key, "source_error_records": errors,
                   "residue_docs": sum(float(v["residue"]) > 0 for v in values),
                   "literal_overlap_docs": sum(float(v["leak"]) > 0 for v in values)}
            for metric in spec["primary_metrics"]:
                nums = [float(v[metric]) for v in values]
                assert all(math.isfinite(v) for v in nums)
                row[metric] = statistics.mean(nums)
                assert abs(row[metric] - summary["models"][key][metric]["mean"]) < 1e-8
            sha(gen); sha(metrics); sha(base / "summary.json")
            scores[arm, model, run] = {v["doc_id"]: v for v in values}
            output_hashes[arm, model, run] = hashlib.sha256(json.dumps(
                [(i, records[i]["output"]) for i in sorted(records)], ensure_ascii=False).encode()).hexdigest()
            if arm in ("full", "without_format"):
                quality_rows.append({"arm": arm, "model": model, "run": run, **quality(records)})
            runs.append(row)
            yield_cpu()
        print(f"AUDITED {arm} {model}", flush=True)

    provenance = []
    for source in sorted({s for _, _, s, _ in selections}):
        root = ROOT / source
        for name in ("promotion.json", "input_manifest.json"):
            path = root / name
            if not path.exists():
                continue
            data = json.loads(path.read_text())
            entries = data["files"] if name == "promotion.json" else data
            for item in entries:
                target = root / item["file"] if name == "promotion.json" else ROOT / item["target"]
                # Living README edits do not change the raw evidence.
                if target.suffix == ".md":
                    continue
                assert sha(target) == item["sha256"], str(target)
            sha(path)
            provenance.append({"manifest": str(path.relative_to(ROOT)), "entries_checked": sum(
                Path(i.get("file", i.get("target", ""))).suffix != ".md" for i in entries)})

    grouped = []
    for arm, model, _, _ in selections:
        selected = [r for r in runs if (r["arm"], r["model"]) == (arm, model)]
        row = {"arm": arm, "model": model, "generation_runs": 1 if model == "Faker-style" else 2, "docs_per_run": 1000}
        for metric in spec["primary_metrics"]:
            vals = [r[metric] for r in selected]
            row[metric + "_mean"], row[metric + "_sd_between_runs"] = statistics.mean(vals), statistics.stdev(vals)
        grouped.append(row)
    assert output_hashes["control", "Faker-style", 1] == output_hashes["control", "Faker-style", 2]
    paired = []
    for model in spec["models"]:
        for run in spec["generation_runs"]:
            a, b = scores["full", model, run], scores["without_format", model, run]
            paired.append({"model": model, "run": run, "comparison": "full-minus-without_format", **{
                metric: statistics.mean(float(a[i][metric]) - float(b[i][metric]) for i in docs)
                for metric in spec["primary_metrics"]}})

    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    def write_csv(name, rows):
        with (out / name).open("w") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
            writer.writeheader(); writer.writerows(rows)
    write_csv("runs.csv", runs); write_csv("aggregate.csv", grouped); write_csv("paired_ablation.csv", paired)
    sha("experiments/exp3/protocol.json"); sha(Path(__file__))
    audit = {"checked_at": datetime.now().astimezone().isoformat(), "status": "reused_raw_and_scores_audited",
             "generation_inference_rerun": False, "bert_rerun": False, "selected_run_cells": len(runs),
             "selected_document_observations": sum(r["n_docs"] for r in runs), "quality": quality_rows,
             "provenance": provenance, "sha256": hashes, "limitations": spec["limitations"]}
    (out / "audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n")
    print("EXP3_REUSE_AUDIT_COMPLETE", flush=True)


if __name__ == "__main__":
    main()
