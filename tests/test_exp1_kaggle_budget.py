import os
from types import SimpleNamespace

import pytest

from scripts import exp1_kaggle_budget as budget


def test_discovery_selects_only_allowlisted_owner_trees(monkeypatch, tmp_path):
    records = {
        10: {'pid': 10, 'ppid': 1, 'wrapper': False},  # Shared IDE/session launcher.
        20: {'pid': 20, 'ppid': 10, 'wrapper': True},
        21: {'pid': 21, 'ppid': 20, 'wrapper': False},
        22: {'pid': 22, 'ppid': 21, 'wrapper': False},
        30: {'pid': 30, 'ppid': 10, 'wrapper': False},  # Unrelated sibling.
    }
    for pid in records:
        (tmp_path / str(pid)).mkdir()
    monkeypatch.setattr(budget, 'PROC', tmp_path)
    monkeypatch.setattr(budget, 'process', lambda pid, uid: records[pid])
    assert [p['pid'] for p in budget.discover(1000)] == [20, 21, 22]


@pytest.mark.parametrize('script,selected', [('run_y50_transfer.py', True),
    ('kaggle_as.py', True), ('audit_other.py', False)])
def test_process_parser_uses_exact_entrypoint_without_exporting_arguments(tmp_path, monkeypatch, script, selected):
    proc = tmp_path / '12'
    proc.mkdir()
    (proc / 'stat').write_text('12 (python worker) ' + ' '.join(['S', '1'] + ['0'] * 17 + ['12345']))
    (proc / 'cmdline').write_bytes(f'python3\0-u\0/work/{script}\0--private\0secret\0'.encode())
    (proc / 'cgroup').write_text('0::/user.slice/example.scope\n')
    monkeypatch.setattr(budget, 'PROC', tmp_path)
    record = budget.process(12, os.getuid())
    assert record['wrapper'] == selected and record['start_ticks'] == 12345
    assert 'secret' not in str(record)
    assert budget.process(12, os.getuid() + 1) is None


@pytest.mark.parametrize('cpu,cpus,io,accepted', [
    ('200000 100000', '8-15', '259:0 rbps=16777216 wbps=16777216', True),
    ('max 100000', '8-15', '259:0 rbps=16777216 wbps=16777216', False),
    ('200000 100000', '0-15', '259:0 rbps=16777216 wbps=16777216', False),
    ('200000 100000', '8-15', '259:0 rbps=max wbps=max', False),
])
def test_budget_checks_actual_cpu_and_io_limits(tmp_path, monkeypatch, cpu, cpus, io, accepted):
    monkeypatch.setattr(budget, 'CGROUP', tmp_path)
    (tmp_path / 'cpu.max').write_text(cpu)
    (tmp_path / 'cpuset.cpus.effective').write_text(cpus)
    (tmp_path / 'io.max').write_text(io)
    original_stat = os.stat
    monkeypatch.setattr(budget.os, 'stat', lambda path, *a, **k:
                        SimpleNamespace(st_rdev=os.makedev(259, 0)) if str(path) == budget.DEVICE
                        else original_stat(path, *a, **k))
    if accepted:
        budget.verify_budget()
    else:
        with pytest.raises(RuntimeError, match='readback differs'):
            budget.verify_budget()
