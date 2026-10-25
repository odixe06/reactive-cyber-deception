import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace


def test_llamacpp_budget_leaves_full_work_estimate_before_request_drain(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "kaggle"))
    import gen_batch_notebook as gen

    for docs in [1, 200, 1000]:
        available = gen.budget_min("llamacpp", docs) - gen.REQUEST_TIMEOUT_S / 60
        assert available >= gen.SETUP_MIN["llamacpp"] + docs / gen.DOCS_PER_MIN["llamacpp"] * 1.3


def test_vllm_worker_shards_cover_every_document_once_per_run(tmp_path, monkeypatch):
    root = Path(__file__).resolve().parents[1]
    monkeypatch.syspath_prepend(str(root / "kaggle"))
    spec = importlib.util.spec_from_file_location("gen_batch_notebook", root / "kaggle/gen_batch_notebook.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    class Engine:
        def __init__(self, **kwargs):
            pass

        def chat(self, conversations, params, **kwargs):
            return [SimpleNamespace(prompt_token_ids=[1], outputs=[SimpleNamespace(
                text=str(p["seed"]), token_ids=[2], finish_reason="stop")]) for p in params]

    monkeypatch.setitem(sys.modules, "vllm", SimpleNamespace(LLM=Engine, SamplingParams=lambda **kwargs: kwargs))
    prompts = tmp_path / "prompts.jsonl"
    prompts.write_text("".join(json.dumps({"doc_id": f"d{i:04d}", "system": "system", "user": "user"}) + "\n"
                               for i in range(10)))
    parts = {}
    for shard in [0, 1]:
        out = tmp_path / f"shard{shard}"
        out.mkdir()
        cfg = {"path": "fake", "name": "model", "params": {"temperature": .7, "top_p": .95, "max_tokens": 10},
               "prompts": str(prompts), "runs": [1, 2], "out_dir": str(out), "chunk": 3,
               "max_model_len": 8192, "chat_kwargs": {}, "shard": [shard, 2]}
        path = out / "config.json"
        path.write_text(json.dumps(cfg))
        monkeypatch.setattr(sys, "argv", ["worker.py", str(path)])
        namespace = {"__name__": "worker_test"}
        exec(module.WORKER, namespace)
        namespace["main"]()
        for run in [1, 2]:
            rows = [json.loads(line) for line in (out / f"model__run{run}.jsonl").open()]
            parts[shard, run] = {r["doc_id"] for r in rows}
            assert len(rows) == len(parts[shard, run]) == 5
            assert all(int(r["raw"]) == run * 100000 + int(r["doc_id"][1:]) for r in rows)
    for run in [1, 2]:
        assert not parts[0, run] & parts[1, run]
        assert parts[0, run] | parts[1, run] == {f"d{i:04d}" for i in range(10)}
