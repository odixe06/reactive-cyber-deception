import json
import csv
from pathlib import Path
from types import SimpleNamespace

import pytest

from experiments import cpu_lock
from experiments.exp1 import run as study_run
from experiments.exp1.resources import verify_allocation
from experiments.exp1.study import CANDIDATES, CONTROLS, METHODS, environment
from rcd.netexp import run_exp1


def lock_files(tmp_path, monkeypatch):
    values = {
        **{f"/sys/fs/cgroup/{unit}/cpuset.cpus.effective": "0-1,8-15"
           for unit in ("system.slice", "user.slice", "init.scope")},
        "/sys/fs/cgroup/rcd.slice/cpuset.cpus.effective": "2-7",
        "/sys/fs/cgroup/rcd.slice/memory.min": str(9 * 2**30),
        "/sys/fs/cgroup/rcd.slice/memory.max": str(9 * 2**30),
        "/sys/fs/cgroup/rcd.slice/memory.swap.max": "0",
        "/sys/fs/cgroup/rcd.slice/cpuset.cpus.partition": "member",
        "/sys/fs/cgroup/rcd.slice/cpuset.cpus.exclusive.effective": "",
        "/proc/irq/default_smp_affinity": "00000000,0000ff03",
        "/sys/devices/virtual/workqueue/cpumask": "ff03",
    }
    for name, value in values.items():
        path = tmp_path / name.lstrip("/")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value)
    monkeypatch.setattr(cpu_lock, "Path", lambda name: tmp_path / name.lstrip("/"))
    records = [{"Name": name, "HostConfig": {"CgroupParent": "rcd.slice"}}
               for name in ("/rcd-controller", "/rcd-lab", "/rcd-ids")]
    monkeypatch.setattr(cpu_lock.subprocess, "check_output", lambda *a, **kw: json.dumps(records))


def test_cpu_lock_records_reserved_budget_and_masks(tmp_path, monkeypatch):
    lock_files(tmp_path, monkeypatch)
    cpu_lock.verify_cpu_lock(tmp_path)
    saved = json.loads((tmp_path / "cpu_lock.json").read_text())
    assert saved["irq_default_mask"] == saved["workqueue_mask"] == 0xff03
    assert saved["memory_min_bytes"] == 9 * 2**30
    assert saved["memory_max_bytes"] == str(9 * 2**30)
    assert saved["memory_swap_max_bytes"] == "0"


@pytest.mark.parametrize('swap_multiplier',[1,2])
def test_allocation_rejects_old_swap_budget(tmp_path,monkeypatch,swap_multiplier):
    budgets={'/rcd-controller':('2',2),'/rcd-lab':('4-7',6),'/rcd-ids':('4-7',1)}
    images={name:name+'-image' for name in budgets}
    records=[{'Name':name,'Image':images[name],
              'HostConfig':{'CpusetCpus':cpus,'Memory':gib*2**30,
                            'MemorySwap':swap_multiplier*gib*2**30}}
             for name,(cpus,gib) in budgets.items()]
    monkeypatch.setattr(cpu_lock.subprocess,'check_output',lambda *a,**kw:json.dumps(records))
    if swap_multiplier==1:
        verify_allocation(tmp_path,images)
    else:
        with pytest.raises(RuntimeError,match='swap is not disabled'):verify_allocation(tmp_path,images)


@pytest.mark.parametrize("name,value", [
    ("/sys/fs/cgroup/rcd.slice/cpuset.cpus.effective", "2-6"),
    ("/sys/fs/cgroup/rcd.slice/memory.min", "0"),
    ("/sys/fs/cgroup/rcd.slice/memory.max", "max"),
    ("/sys/fs/cgroup/rcd.slice/memory.swap.max", "max"),
    ("/sys/fs/cgroup/rcd.slice/memory.swap.max", "4096"),
    ("/sys/fs/cgroup/rcd.slice/cpuset.cpus.partition", "root invalid (test)"),
    ("/sys/fs/cgroup/rcd.slice/cpuset.cpus.exclusive.effective", "2-7"),
    ("/sys/devices/virtual/workqueue/cpumask", "ffff"),
    ("/proc/irq/default_smp_affinity", "ffff"),
    ("/sys/fs/cgroup/user.slice/cpuset.cpus.effective", "0-15"),
])
def test_rejects_partial_lock_even_if_container_parents_correct(tmp_path, monkeypatch, name, value):
    lock_files(tmp_path, monkeypatch)
    (tmp_path / name.lstrip("/")).write_text(value)
    with pytest.raises(RuntimeError, match="CPU lock not active"):
        cpu_lock.verify_cpu_lock(tmp_path)


def test_plaintext_missing_lock_prevents_workload(tmp_path, monkeypatch):
    commands = []
    monkeypatch.setattr(run_exp1, "ROOT", tmp_path)
    monkeypatch.setattr(run_exp1, "start_stack", lambda *_: True)
    monkeypatch.setattr(run_exp1, "sh", lambda cmd, *a, **kw: commands.append(cmd))
    monkeypatch.setattr(study_run, "verify_startup", lambda *_: None)

    def reject(_):
        raise RuntimeError("CPU lock not active")

    monkeypatch.setattr(study_run, "verify_cpu_lock", reject)
    run = run_exp1.run_one("one", "nosat", 1, 250, 30, .015, tmp_path / "baseline",
                          preflight=lambda path: study_run.locked_startup(path, {}, []))
    assert not any("/work/lab/exp1.py" in cmd for cmd in commands)
    assert not (run / "meta.json").exists()
    assert "CPU lock not active" in (run / "startup_error.txt").read_text()


def test_all_plaintext_arms_and_controls_use_locked_overlay():
    for arm in METHODS + CANDIDATES + CONTROLS:
        files = environment(arm, "seq")["COMPOSE_FILE"].split(":")
        assert any(Path(name).name == "compose.locked.yaml" for name in files)


def test_irq_change_during_workload_rejected(tmp_path, monkeypatch):
    lock_files(tmp_path, monkeypatch)
    irq = tmp_path / 'proc/irq/10/smp_affinity_list'
    irq.parent.mkdir()
    irq.write_text('0-1,8-15')
    cpu_lock.verify_cpu_lock(tmp_path)
    (tmp_path / 'cpu_lock_before_workload.json').write_text((tmp_path / 'cpu_lock.json').read_text())
    irq.write_text('0-15')
    with pytest.raises(RuntimeError, match='lock changed during workload'):
        cpu_lock.verify_cpu_lock(tmp_path)


def test_balanced_root_partition_is_recorded_and_exclusive(tmp_path, monkeypatch):
    lock_files(tmp_path, monkeypatch)
    for name, value in [('cpuset.cpus.partition', 'root'),
                        ('cpuset.cpus.exclusive.effective', '2-7')]:
        (tmp_path / 'sys/fs/cgroup/rcd.slice' / name).write_text(value)
    cpu_lock.verify_cpu_lock(tmp_path)
    saved = json.loads((tmp_path / 'cpu_lock.json').read_text())
    assert saved['cpu_partition'] == 'root' and saved['exclusive_cpus_effective'] == '2-7'


def test_noise_monitor_separates_reserved_cpu_load(tmp_path, monkeypatch):
    monkeypatch.setattr(run_exp1.psutil, 'cpu_percent',
                        lambda percpu=False: [100 if 2 <= cpu < 8 else 0 for cpu in range(16)] if percpu else 37.5)
    monkeypatch.setattr(run_exp1.psutil, 'virtual_memory', lambda: SimpleNamespace(total=16*2**30, available=8*2**30))
    monkeypatch.setattr(run_exp1.psutil, 'swap_memory', lambda: SimpleNamespace(sout=0))
    monitor = run_exp1.HostMonitor(tmp_path / 'host.csv')
    waits = iter([False, True])
    monitor.stop = SimpleNamespace(wait=lambda _: next(waits))
    monitor.run()
    with monitor.out.open() as stream:
        sample = next(csv.DictReader(stream))
    assert float(sample['host_cpu_pct']) == 37.5
    assert float(sample['housekeeping_cpu_pct']) == 0
    assert float(sample['host_mem_available_mb']) == 8192
