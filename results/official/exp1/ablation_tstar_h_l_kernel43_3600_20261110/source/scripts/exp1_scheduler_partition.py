"""Reversible trial: exclusive lab scheduler partition, preserving load balancing."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments.cpu_lock import verify_cpu_lock

BASE = Path('/sys/fs/cgroup/rcd.slice')
STATE = Path('/run/rcd-exp1-scheduler-partition.json')
FIELDS = ('cpuset.cpus.partition', 'cpuset.cpus.exclusive',
          'cpuset.cpus.exclusive.effective', 'cpuset.cpus.effective')


def capture():
    return {name: (BASE / name).read_text().strip() for name in FIELDS}


def require_idle():
    records = json.loads(subprocess.check_output(
        ['docker', 'inspect', 'rcd-controller', 'rcd-lab', 'rcd-ids'], text=True))
    if any(r['State']['Running'] for r in records):
        raise RuntimeError('Stop the measured containers before changing the partition')
    with tempfile.TemporaryDirectory(prefix='rcd-partition-check-') as tmp:
        verify_cpu_lock(Path(tmp))


def write(name, value):
    (BASE / name).write_text(value + '\n')


def wait_for(expected):
    deadline = time.monotonic() + 2
    stable = None
    while time.monotonic() < deadline:
        if capture() == expected:
            stable = time.monotonic() if stable is None else stable
            if time.monotonic() - stable >= .25:
                return
        else:
            stable = None
        time.sleep(.025)
    raise RuntimeError(f'Partition readback mismatch: expected={expected}, actual={capture()}')


def restore_values(before):
    # Relinquish the partition before releasing its exclusive CPUs.
    write('cpuset.cpus.partition', 'member')
    write('cpuset.cpus.exclusive', before['cpuset.cpus.exclusive'])
    wait_for(before)


def apply():
    require_idle()
    before = capture()
    if STATE.exists():
        raise RuntimeError(f'Snapshot already exists: {STATE}; inspect or restore first')
    if before != dict(zip(FIELDS, ('member', '', '', '2-7'))):
        raise RuntimeError(f'Expected the existing member lab cpuset: {before}')
    after = dict(zip(FIELDS, ('root', '2-7', '2-7', '2-7')))
    receipt = {'boot_id': Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
               'before': before, 'after': after, 'phase': 'prepared'}
    fd = os.open(STATE, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w') as fh:
        json.dump(receipt, fh, indent=2)
    try:
        write('cpuset.cpus.exclusive', '2-7')
        write('cpuset.cpus.partition', 'root')
        wait_for(after)
        require_idle()
        receipt['phase'] = 'applied'
        STATE.write_text(json.dumps(receipt, indent=2) + '\n')
    except BaseException:
        restore_values(before)
        STATE.unlink()
        raise
    print('LAB_PARTITION_ROOT_VERIFIED; CPU2-7 exclusive; within-lab balancing retained')
    print(f'Snapshot: {STATE}; restore: sudo python3 scripts/exp1_scheduler_partition.py restore')


def restore():
    require_idle()
    receipt = json.loads(STATE.read_text())
    if receipt['boot_id'] != Path('/proc/sys/kernel/random/boot_id').read_text().strip():
        raise RuntimeError('Snapshot belongs to another boot')
    if capture() not in (receipt['before'], receipt['after']):
        raise RuntimeError('Partition drifted; preserve snapshot and inspect before restoring')
    restore_values(receipt['before'])
    STATE.unlink()
    print('LAB_PARTITION_RESTORED; original CPU/RAM budgets retained')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('plan', 'apply', 'restore'))
    args = parser.parse_args()
    if args.action == 'plan':
        require_idle()
        print(json.dumps({'current': capture(), 'target_partition': 'root',
                          'target_exclusive_cpus': '2-7', 'snapshot_exists': STATE.exists(),
                          'cache_or_memory_bandwidth_partitioned': False}, indent=2))
        return
    if os.geteuid() != 0:
        raise SystemExit('Root required; run this action with sudo')
    {'apply': apply, 'restore': restore}[args.action]()


if __name__ == '__main__':
    main()
