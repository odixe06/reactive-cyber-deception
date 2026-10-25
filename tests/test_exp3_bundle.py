import importlib.util
import io
import json
import tarfile
from pathlib import Path

import pytest

from rcd.honeydata.generate import load_done


def test_resume_does_not_skip_null_output(tmp_path):
    path = tmp_path / "generation.jsonl"
    path.write_text(json.dumps({"doc_id": "d0", "error": None, "output": None}) + "\n")
    assert load_done(path) == {}


def load_builder(monkeypatch):
    root = Path(__file__).resolve().parents[1]
    monkeypatch.syspath_prepend(str(root / "kaggle"))
    spec = importlib.util.spec_from_file_location("eval_notebook", root / "kaggle/eval_notebook.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_eval_bundle_uses_last_success_and_retains_source(tmp_path, monkeypatch):
    module = load_builder(monkeypatch)
    corpus = tmp_path / "corpus.jsonl"
    corpus.write_text("".join(json.dumps({"doc_id": f"d{i}"}) + "\n" for i in range(1000)))
    generations = tmp_path / "results/run1/generations"
    generations.mkdir(parents=True)
    source = generations / "gemini.jsonl"
    records = [{"doc_id": "d0", "error": "old failure", "output": None}]
    records += [{"doc_id": f"d{i}", "error": None, "output": f"ok {i}"} for i in range(1000)]
    records.append({"doc_id": "d0", "error": "late failure", "output": None})
    original = "".join(json.dumps(r) + "\n" for r in records)
    source.write_text(original)
    out = tmp_path / "build"
    module.build("owner", [1], ["gemini"], corpus, tmp_path / "results", out, 20)
    with tarfile.open(out / "dataset/bundle.tar.gz") as tar:
        packed = [json.loads(line) for line in io.TextIOWrapper(tar.extractfile("run1/generations/gemini.jsonl"))]
    assert len(packed) == 1000
    assert packed[0]["output"] == "ok 0"
    assert source.read_text() == original
    records[-1] = {"doc_id": "unknown", "output": "bad id", "error": None}
    source.write_text("".join(json.dumps(r) + "\n" for r in records))
    with pytest.raises(ValueError, match="corpus"):
        module.build("owner", [1], ["gemini"], corpus, tmp_path / "results", out, 20)
