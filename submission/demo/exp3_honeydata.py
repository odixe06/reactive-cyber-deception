"""Display one synthetic Exp3 memo, its masked form and honeydata generated live."""

import argparse
import os
import sys
import time
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from submission.demo.exp1_two import LAB_PYTHON, ROOT, create_take
from rcd.honeydata.sanitize import sanitize

CORPUS = ROOT / "data/corpus/docs_v2.jsonl"
LATEST = ROOT / "submission/demo/runs/exp3_live_latest"
DOC_ID = "d0000"
AUTHOR_LINE = re.compile(r"From: (.+?) \(Employee ID: (.+?)\), .+")


def jsonl_row(path):
    with path.open() as source:
        for line in source:
            row = json.loads(line)
            if row["doc_id"] == DOC_ID:
                return row
    raise SystemExit(f"Thiếu {DOC_ID} trong {path.relative_to(ROOT)}")


def field(line, prefix):
    if not line.startswith(prefix):
        raise SystemExit(f"Thiếu trường {prefix.strip()} trong memo {DOC_ID}.")
    return line.removeprefix(prefix)


def memo_fields(text):
    lines = text.splitlines()
    author = next((line for line in lines if line.startswith("From: ")), "")
    match = AUTHOR_LINE.fullmatch(author)
    signature = lines[-2].split(" | ")
    if not match or len(signature) != 4 or signature[0] != match[1]:
        raise SystemExit(f"Không khớp dòng người gửi và chữ ký trong memo {DOC_ID}.")
    return {
        "Người gửi": match[1],
        "Mã nhân viên": match[2],
        "Dự án": field(next((line for line in lines if line.startswith("Project: ")), ""), "Project: "),
        "Email": signature[2],
    }


def show_document(text, full):
    if full:
        print(text)
        return
    lines = text.splitlines()
    print("\n".join(lines[:10]))
    print(f"\n[… lược {len(lines) - 13} dòng thân memo …]\n")
    print("\n".join(lines[-3:]))


def show_comparison(result):
    versions = [memo_fields(result[key]) for key in ("original", "masked", "honey")]
    for label in versions[0]:
        before, placeholder, after = (fields[label] for fields in versions)
        print(f"{label}")
        print(f"  Gốc      {before}")
        print(f"  Che      {placeholder}")
        print(f"  Honey    {after}")

    metrics = result["metrics"]
    print(f"\nFC {metrics['fc']:.4f} | SS_doc {metrics['ss_doc']:.4f}")
    print(f"Tỷ lệ giá trị gốc còn lại: {metrics['leak']:.1%} | "
          f"Placeholder còn lại: {metrics['residue']}")
    fields = result["hybrid"]
    print(f"Trường dùng giá trị model: {fields['model_fields']}/{fields['total_fields']} | "
          f"Faker fallback: {fields['fallback_fields']}")


def generate(doc, masked, mapping):
    from dotenv import load_dotenv
    from google import genai
    from google.genai import types
    from experiments.exp3.gemini_generate import MODEL, PARAMS
    from rcd.honeydata import metrics
    from rcd.honeydata.entity_repair import EntityRepair
    from rcd.honeydata.processing import field_messages, repair_fields

    take = create_take(LATEST, "exp3_live_", ".")
    try:
        load_dotenv(ROOT / ".env")
        key = os.environ.get("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("Thiếu GEMINI_API_KEY trong môi trường hoặc .env.")
        system, user = field_messages(masked, mapping)
        if any(info["value"] in user or info["value"] in system for info in mapping.values()):
            raise RuntimeError("Prompt còn chứa giá trị gốc đã đánh dấu.")
        print(f"Đang gửi một yêu cầu cho {MODEL}, memo {DOC_ID} đã che PII.", flush=True)
        options = types.HttpOptions(timeout=120_000, retry_options=types.HttpRetryOptions(attempts=1))
        config = types.GenerateContentConfig(system_instruction=system, temperature=PARAMS.temperature,
                                             top_p=PARAMS.top_p, max_output_tokens=PARAMS.max_tokens)
        try:
            with genai.Client(api_key=key, http_options=options) as client:
                response = client.models.generate_content(model=MODEL, contents=user, config=config)
        except Exception as error:
            code = getattr(error, "code", None)
            suffix = f", mã {code}" if isinstance(code, int) else ""
            raise RuntimeError(f"Gemini API thất bại ({type(error).__name__}{suffix}).") from None
        raw = response.text
        if not raw:
            raise RuntimeError("Gemini trả nội dung rỗng.")
        hybrid, stages = repair_fields(raw, doc, masked, mapping, sentence_style=True)
        if not stages["model_fields"]:
            raise RuntimeError("Phản hồi Gemini không cung cấp trường hợp lệ để minh họa.")
        honey, entity = EntityRepair(registry=True, canonical_phone=True).repair(doc, hybrid)
        result = {
            "doc_id": DOC_ID, "model": MODEL, "created_at": datetime.now(timezone.utc).isoformat(),
            "original": doc["text"], "masked": masked, "honey": honey, "model_output": raw,
            "hybrid": stages, "entity": entity,
            "metrics": {"fc": metrics.fc(doc["text"], honey), "ss_doc": metrics.ss(doc["text"], honey),
                        "leak": metrics.leakage(honey, mapping), "residue": metrics.residue(honey)},
        }
        temp = take / "result.tmp"
        temp.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
        temp.replace(take / "result.json")
        return result
    except (RuntimeError, ValueError, KeyboardInterrupt) as error:
        message = str(error) or "Đã dừng lượt sinh."
        (take / "failure.txt").write_text(message + "\n")
        raise SystemExit(message) from None


def load_result():
    if not LATEST.is_file():
        raise SystemExit("Chạy terminal 3 và đợi dòng Take: trước.")
    take = ROOT / LATEST.read_text().strip()
    print(f"Take: {take.relative_to(ROOT)}", flush=True)
    while not (take / "result.json").is_file():
        if (take / "failure.txt").is_file():
            raise SystemExit((take / "failure.txt").read_text().strip())
        time.sleep(1)
    return json.loads((take / "result.json").read_text())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("original", "masked", "honey", "compare"))
    parser.add_argument("--full", action="store_true", help="Hiện toàn văn ở ba chế độ tài liệu.")
    args = parser.parse_args()

    try:
        if args.mode == "compare":
            result = load_result()
            print(f"ĐỐI CHIẾU {DOC_ID} | {result['model']} | LƯỢT VỪA SINH\n")
            show_comparison(result)
            return

        doc = jsonl_row(CORPUS)
        original = doc["text"]
        masked, mapping = sanitize(original, doc["pii"])
        if args.mode == "honey":
            if Path(sys.executable).resolve() != LAB_PYTHON.resolve():
                os.execv(LAB_PYTHON, [str(LAB_PYTHON), "-B", "-u", "-m", "demo.exp3_honeydata", *sys.argv[1:]])
            result = generate(doc, masked, mapping)
            print(f"HONEYDATA VỪA SINH | {DOC_ID} | {result['model']}\n")
            show_document(result["honey"], args.full)
        elif args.mode == "masked":
            print(f"SAU KHI CHE PII | {DOC_ID}\n")
            show_document(masked, args.full)
        else:
            print(f"GỐC (DỮ LIỆU TỔNG HỢP) | {DOC_ID}\n")
            show_document(original, args.full)
    except FileNotFoundError as error:
        raise SystemExit(f"Thiếu artifact Exp3: {error.filename}") from error


if __name__ == "__main__":
    main()
