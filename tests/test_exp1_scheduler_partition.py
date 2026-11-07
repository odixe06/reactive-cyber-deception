import json
import pytest

from scripts import exp1_scheduler_partition as partition


@pytest.fixture
def kernel(tmp_path, monkeypatch):
    base = tmp_path / 'cgroup'
    base.mkdir()
    before = dict(zip(partition.FIELDS, ('member', '', '', '2-7')))
    for name, value in before.items():
        (base / name).write_text(value)
    monkeypatch.setattr(partition, 'BASE', base)
    monkeypatch.setattr(partition, 'STATE', tmp_path / 'state.json')
    monkeypatch.setattr(partition, 'require_idle', lambda: None)
    original_write = partition.write

    def write(name, value):
        original_write(name, value)
        if name == 'cpuset.cpus.partition':
            (base / 'cpuset.cpus.exclusive.effective').write_text('2-7' if value == 'root' else '')

    monkeypatch.setattr(partition, 'write', write)
    return base, before


def test_partition_apply_restore_keeps_original_receipt_and_balancing(kernel):
    _, before = kernel
    partition.apply()
    receipt = json.loads(partition.STATE.read_text())
    assert receipt['phase'] == 'applied' and receipt['before'] == before
    assert partition.capture()['cpuset.cpus.partition'] == 'root'
    assert partition.STATE.stat().st_mode & 0o777 == 0o600
    partition.restore()
    assert partition.capture() == before and not partition.STATE.exists()


def test_partition_write_failure_restores_member_and_clears_receipt(kernel, monkeypatch):
    _, before = kernel
    original_write = partition.write

    def fail_root(name, value):
        if value == 'root':
            raise OSError('kernel rejected exclusive partition')
        original_write(name, value)

    monkeypatch.setattr(partition, 'write', fail_root)
    with pytest.raises(OSError, match='kernel rejected'):
        partition.apply()
    assert partition.capture() == before and not partition.STATE.exists()


def test_partition_refuses_overwriting_snapshot(kernel):
    partition.STATE.write_text('original')
    with pytest.raises(RuntimeError, match='Snapshot already exists'):
        partition.apply()
    assert partition.STATE.read_text() == 'original'


def test_partition_restore_refuses_drift_and_retains_receipt(kernel):
    base, _ = kernel
    partition.apply()
    (base / 'cpuset.cpus.partition').write_text('root invalid (test)')
    with pytest.raises(RuntimeError, match='drifted'):
        partition.restore()
    assert partition.STATE.exists()
