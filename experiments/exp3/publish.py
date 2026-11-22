"""Publish audited Exp3 reuse as baseline/full/ablation views without copying or editing raw."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    root = ROOT / parser.parse_args().root
    if (root / 'CURRENT_CLASSIFICATION.json').exists():
        raise RuntimeError('Historical P5 comparison superseded; use experiments.exp3.canonical_publish')
    audit = json.loads((root / "audit.json").read_text())
    assert audit["status"] == "reused_raw_and_scores_audited"
    spec = json.loads((ROOT / "experiments/exp3/protocol.json").read_text())
    assert hashlib.sha256((ROOT / "experiments/exp3/protocol.json").read_bytes()).hexdigest() == audit["sha256"]["experiments/exp3/protocol.json"]
    runs = list(csv.DictReader((root / "runs.csv").open()))
    aggregate = list(csv.DictReader((root / "aggregate.csv").open()))
    paths = {"baseline": "baseline", "full": "full", "without_format": "ablation/without_format",
             "hybrid": "cumulative/hybrid", "typed": "cumulative/typed",
             "entity_surface": "cumulative/entity_surface", "control": "controls"}
    catalog = []
    for row in runs:
        target = root / paths[row["arm"]] / row["model"] / f"r{row['run']}"
        target.mkdir(parents=True, exist_ok=True)
        source = ROOT / row["source_root"] / f"run{row['run']}"
        selected = {**row, "files": {}}
        for name, src in (("generations.jsonl", source / "generations" / (row["source_key"] + ".jsonl")),
                          ("metrics.csv", source / "metrics" / (row["source_key"] + ".csv"))):
            link = target / name
            if link.is_symlink():
                link.unlink()
            if not link.exists():
                os.link(src, link)
            assert os.path.samefile(link, src) and link.is_file()
            selected["files"][name] = {"source": str(src.relative_to(ROOT)),
                                      "sha256": audit["sha256"][str(src.relative_to(ROOT))]}
        (target / "selection.json").write_text(json.dumps(selected, ensure_ascii=False, indent=2) + "\n")
        catalog.append(selected)
    (root / "selection.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n")
    (root / "protocol.json").write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n")

    def table(arms):
        lines = ["| Nhánh | Model | FC | CC BERT | SS_doc |", "|---|---|---:|---:|---:|"]
        for row in aggregate:
            if row["arm"] not in arms:
                continue
            values = [f"{float(row[m + '_mean']):.6f} ± {float(row[m + '_sd_between_runs']):.6f}"
                      if row["model"] != "Faker-style" else f"{float(row[m + '_mean']):.6f}"
                      for m in spec["primary_metrics"]]
            lines.append("| " + " | ".join([row["arm"], row["model"], *values]) + " |")
        return "\n".join(lines)

    report = """# Exp3 — baseline, full và ablation tái sử dụng

User cho phép tái sử dụng và đưa official ngày 2026-11-17. Không gọi LLM, không chấm BERT lại.
Raw giữ tại cohort gốc; thư mục dưới đây dùng hardlink, selection.json ghi source/SHA từng file.
Audit exact1000 ID/ô, metric finite/khớp summary, historical hashes và quality nằm ở [audit.json](audit.json).
Đây là tổng hợp retrospective, không phải campaign fresh. Không đổi phương pháp để đạt điểm.

Mỗi model/nhánh có **2 lần sinh × 1000 tài liệu**. Bảng ghi mean ± sample SD giữa hai run means;
không coi 2000 tài liệu là 2000 replicate model. Faker cùng output ở hai file: **N độc lập=1**, không báo SD giả.
CC chính = CC_bert_text_idx, SS = SS_doc, corpus v2; model/encoder khác bài được khai báo bên dưới.

## Baseline

Faithful: model sinh toàn văn từ sanitized template; giữ lỗi/residue. Llama/gpt/Qwen lấy faithful chấm lại cùng runtime với hybrid.
Gemini chỉ có baseline; chưa có full/ablation tương ứng nên không điền hoặc suy điểm.

""" + table({"baseline"}) + """

## Full cải tiến

Full = JSON field generation/parser/renderer/typed Faker/sentence style + typed repair + canonical PHONE/EMAIL registry + P5 format repair.
Đây là pipeline có phần mềm hỗ trợ; khoảng một nửa field ở stage P5 được sinh lại bằng chương trình.
Không gọi điểm này là năng lực LLM thuần hay bằng chứng đánh lừa attacker.

""" + table({"full", "control"}) + """

## Ablation full: bỏ format repair

`without_format` là canonical parent/control chấm cùng session GPU với full; đúng phép bỏ stage format.
Chênh lệch từng run/model theo doc ID ở [paired_ablation.csv](paired_ablation.csv).
Chưa có leave-one-out đủ1000 cho mọi module khác của full; không lấy pilot100 thay N1000.

""" + table({"without_format"}) + """

## Các bước tích lũy đã có

Hybrid → typed → entity_surface → canonical (`without_format`) → full.
Đây là ladder/predecessor, không phải mọi nhánh chỉ bỏ một module của full. Entity_surface có collision PHONE sau chuẩn hóa; giữ outcome.

""" + table({"hybrid", "typed", "entity_surface"}) + "\n\n## Quality PHONE/EMAIL sau toàn pipeline\n\n"
    report += "| Nhánh | Model/run | PHONE distinct/entities | PHONE collision/inconsistency | EMAIL collision/inconsistency |\n|---|---|---:|---:|---:|\n"
    for q in audit["quality"]:
        p, e = q["PHONE"], q["EMAIL"]
        report += f"| {q['arm']} | {q['model']}/r{q['run']} | {p['distinct_normalized']}/{p['source_entities']} | {p['collisions']}/{p['inconsistent_entities']} | {e['collisions']}/{e['inconsistent_entities']} |\n"
    report += "\nP5 giữ PHONE2000/2000 nhưng EMAIL có73–105 nhóm collision/run và3 entity không nhất quán ở mọi model/run; canonical control đều0. Đây là regression của full hiện tại, không sửa pipeline hoặc loại mẫu để che lỗi.\n"
    report += "\nFull tăng cả3metric so với without_format, nhưng Qwen SS vẫn giảm so baseline faithful.\n\n## Giới hạn và nguồn\n\n"
    report += "\n".join("- " + v for v in spec["limitations"])
    report += "\n- Llama-3-8B là model bài; gpt-oss-20B thay GPT-3.5, Gemini flash-lite thay Gemini1.5Pro. Qwen là bổ sung, báo riêng.\n- Trường nguồn/seed và rules có ở metadata cohort gốc. Không có BERT/model weights hash đầy đủ ở mọi cohort cũ; chỉ xác nhận metric/encoder được ghi và hash raw/CSV hiện có.\n"
    (root / "REPORT.md").write_text(report)
    (root / "README.md").write_text("# Exp3 official — kết quả tái sử dụng\n\n[Báo cáo baseline/full/ablation](REPORT.md), [audit](audit.json), [protocol](protocol.json), [catalog nguồn/SHA](selection.json).\n\n`baseline/`, `full/`, `ablation/without_format/`, `cumulative/`, `controls/` chứa view chọn nguồn; hardlink giữ raw nguyên byte, còn tồn tại nếu đường dẫn trial gốc được dọn. Không gọi lại LLM/BERT.\n")
    print(f"EXP3_OFFICIAL_PUBLISHED {len(runs)} cells, {len(catalog) * 2} raw/metric links")


if __name__ == "__main__":
    main()
