"""Transient status/pull errors must not silently lose launched cloud jobs."""
import importlib.util
from pathlib import Path
import sys

spec=importlib.util.spec_from_file_location('kaggle_watch',Path(__file__).resolve().parents[1]/'scripts/kaggle_watch.py')
watch=importlib.util.module_from_spec(spec);spec.loader.exec_module(watch)


def test_watcher_retries_unknown_status_and_failed_pull(monkeypatch):
    states=iter(['UNKNOWN','COMPLETE','COMPLETE'])
    pulls=[]
    monkeypatch.setattr(sys,'argv',['kaggle_watch','owner/job','--interval','0'])
    monkeypatch.setattr(watch,'status',lambda ref:next(states))
    monkeypatch.setattr(watch.time,'sleep',lambda seconds:None)
    def pull(ref):
        pulls.append(ref)
        return 1 if len(pulls)==1 else 0
    monkeypatch.setattr(watch,'pull',pull)
    watch.main()
    assert pulls==['owner/job','owner/job']
    assert list(states)==[]
