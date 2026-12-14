"""Bound known local Kaggle launcher trees; remote jobs and other apps keep running."""
import argparse
import errno
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments.cpu_lock import verify_cpu_lock

PROC = Path('/proc')
CGROUP = Path('/sys/fs/cgroup/rcdkaggle.slice')
STATE = Path('/run/rcd-exp1-kaggle-budget.json')
SLICE = 'rcdkaggle.slice'  # No dash: must be a sibling, not a child of rcd.slice.
DEVICE = '/dev/nvme0n1'
RATE = 16 * 2**20
QUOTA = 2_000_000  # systemd microseconds per second: 200%, shared by all scopes.
INFINITY = 2**64 - 1
ENTRYPOINTS = {'kaggle_as.py', 'run_y50_transfer.py'}


def process(pid, uid):
    path = PROC / str(pid)
    if path.stat().st_uid != uid:
        return None
    fields = (path / 'stat').read_text().rsplit(')', 1)[1].split()
    args = (path / 'cmdline').read_bytes().split(b'\0')
    first = next((a for a in args[1:] if a and not a.startswith(b'-')), b'')
    wrapper = bool(args and Path(os.fsdecode(args[0])).name.startswith('python')
                   and not any(a in (b'-c', b'-m') for a in args[1:args.index(first)])
                   and Path(os.fsdecode(first)).name in ENTRYPOINTS)
    return {'pid': pid, 'ppid': int(fields[1]), 'start_ticks': int(fields[19]),
            'wrapper': wrapper, 'cgroup': (path / 'cgroup').read_text().strip().split('::', 1)[1]}


def discover(uid):
    records = {}
    for path in PROC.iterdir():
        if not path.name.isdecimal():
            continue
        try:
            record = process(int(path.name), uid)
            if record:
                records[record['pid']] = record
        except (OSError, ValueError, IndexError):
            continue  # A process may exit during this read-only snapshot.
    selected = {pid for pid, record in records.items() if record['wrapper']}
    while True:
        expanded = selected | {pid for pid, record in records.items() if record['ppid'] in selected}
        if expanded == selected:
            return [records[pid] for pid in sorted(selected)]
        selected = expanded


def budget_properties(dbus, release=False):
    rate = INFINITY if release else RATE
    cpus = bytes((3, 255)) if release else bytes((0, 255))
    return [('AllowedCPUs', dbus.ByteArray(cpus)),
            ('CPUQuotaPerSecUSec', dbus.UInt64(INFINITY if release else QUOTA)),
            ('IOReadBandwidthMax', dbus.Array([(DEVICE, dbus.UInt64(rate))], signature='(st)')),
            ('IOWriteBandwidthMax', dbus.Array([(DEVICE, dbus.UInt64(rate))], signature='(st)'))]


def require_idle():
    records = json.loads(subprocess.check_output(
        ['docker', 'inspect', 'rcd-controller', 'rcd-lab', 'rcd-ids'], text=True))
    if any(r['State']['Running'] for r in records):
        raise RuntimeError('Stop the measured stack before changing background budgets')
    with tempfile.TemporaryDirectory(prefix='rcd-kaggle-check-') as tmp:
        verify_cpu_lock(Path(tmp))


def verify_budget(released=False):
    quota, period = (CGROUP / 'cpu.max').read_text().split()
    expected_cpus = '0-1,8-15' if released else '8-15'
    if ((quota != 'max' if released else quota == 'max' or int(quota) != 2 * int(period))
            or (CGROUP / 'cpuset.cpus.effective').read_text().strip() != expected_cpus):
        raise RuntimeError('CPU budget readback differs; no measurement may start')
    device = os.stat(DEVICE).st_rdev
    key = f'{os.major(device)}:{os.minor(device)}'
    entries = {row.split()[0]: dict(item.split('=') for item in row.split()[1:])
               for row in (CGROUP / 'io.max').read_text().splitlines()}
    row = entries.get(key, {})
    expected_rate = 'max' if released else str(RATE)
    if any(row.get(name, 'max') != expected_rate for name in ('rbps', 'wbps')):
        raise RuntimeError('I/O budget readback differs; preserve receipt and inspect')


def wait_for_budget(released=False):
    deadline = time.monotonic() + 3
    while True:
        try:
            verify_budget(released)
            return
        except (FileNotFoundError, RuntimeError):
            if time.monotonic() >= deadline:
                raise
            time.sleep(.05)


def wait_for_enrolment(records, uid, scope):
    deadline = time.monotonic() + 3
    expected = '/' + SLICE + '/' + scope
    while True:
        pending = []
        for record in records:
            try:
                current = process(record['pid'], uid)
            except FileNotFoundError:
                continue
            if current and current['start_ticks'] == record['start_ticks'] and current['cgroup'] != expected:
                pending.append(record['pid'])
        if not pending:
            return
        if time.monotonic() >= deadline:
            raise RuntimeError(f'Scope enrolment incomplete: {pending}; retain receipt, do not stop tasks')
        time.sleep(.05)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('plan', 'apply', 'release'))
    args = parser.parse_args()
    uid = int(os.environ.get('SUDO_UID', os.getuid()))
    if uid == 0:
        raise SystemExit('Run via sudo from the task owner; SUDO_UID must identify that owner')
    selected = discover(uid)
    if args.action == 'plan':
        print(json.dumps({'owner_uid': uid, 'selected': selected, 'allowed_cpus': '8-15',
                          'total_cpu_quota_percent': 200, 'read_write_each_bytes_per_s': RATE,
                          'device': DEVICE, 'new_children_of_enrolled_parents_covered': True,
                          'unrelated_new_launchers_auto_covered': False}, indent=2))
        return
    if os.geteuid() != 0:
        raise SystemExit('Root required; run this action with sudo')
    require_idle()
    import dbus
    manager = dbus.Interface(dbus.SystemBus().get_object(
        'org.freedesktop.systemd1', '/org/freedesktop/systemd1'),
        'org.freedesktop.systemd1.Manager')
    boot = (PROC / 'sys/kernel/random/boot_id').read_text().strip()
    if args.action == 'release':
        receipt = json.loads(STATE.read_text())
        if receipt['boot_id'] != boot or receipt['owner_uid'] != uid:
            raise RuntimeError('Budget receipt belongs to another boot')
        manager.SetUnitProperties(SLICE, True, budget_properties(dbus, release=True))
        wait_for_budget(released=True)
        receipt['released'] = True
        STATE.write_text(json.dumps(receipt, indent=2) + '\n')
        print('KAGGLE_LIMITS_RELEASED; no scope stopped or process signalled')
        return
    if STATE.exists():
        receipt = json.loads(STATE.read_text())
        if receipt['boot_id'] != boot or receipt['owner_uid'] != uid or receipt.get('released'):
            raise RuntimeError('Existing budget receipt requires inspection before reuse')
    else:
        if CGROUP.exists():
            raise RuntimeError('Unowned rcdkaggle.slice already exists; refusing to alter it')
        # Record ownership before creating a unit; retain receipt on partial failure.
        receipt = {'boot_id': boot, 'owner_uid': uid, 'scopes': [], 'released': False}
        fd = os.open(STATE, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, 'w') as fh:
            json.dump(receipt, fh, indent=2)
        manager.StartTransientUnit(SLICE, 'fail', budget_properties(dbus) +
                                   [('StopWhenUnneeded', dbus.Boolean(False))], [])
    wait_for_budget()
    selected = [p for p in selected if not p['cgroup'].startswith('/' + SLICE + '/')]
    fds = []
    try:
        enrolled = []
        for record in selected:
            try:
                fd = os.pidfd_open(record['pid'])
            except OSError as error:
                if error.errno == errno.ESRCH:
                    continue
                raise
            fds.append(fd)
            try:
                current = process(record['pid'], uid)
            except FileNotFoundError:
                os.close(fds.pop())
                continue
            if current is None or current['start_ticks'] != record['start_ticks']:
                raise RuntimeError('Process identity changed; refuse enrolment')
            enrolled.append(record)
        if enrolled:
            name = f'rcdkaggle-live-{time.time_ns()}.scope'
            properties = [('Slice', dbus.String(SLICE)),
                          ('PIDFDs', dbus.Array([dbus.types.UnixFd(fd) for fd in fds], signature='h'))]
            receipt['scopes'].append({'unit': name, 'processes': enrolled})
            STATE.write_text(json.dumps(receipt, indent=2) + '\n')
            manager.StartTransientUnit(name, 'fail', properties, [])
            wait_for_enrolment(enrolled, uid, name)
    finally:
        for fd in fds:
            os.close(fd)
    uncovered = [p['pid'] for p in discover(uid) if not p['cgroup'].startswith('/' + SLICE + '/')]
    print(json.dumps({'slice': SLICE, 'cpu_max': (CGROUP / 'cpu.max').read_text().strip(),
                      'effective_cpus': (CGROUP / 'cpuset.cpus.effective').read_text().strip(),
                      'io_max': (CGROUP / 'io.max').read_text().strip(),
                      'unenrolled_now': uncovered,
                      'new_children_of_enrolled_parents_covered': True,
                      'unrelated_new_launchers_auto_covered': False}, indent=2))
    if uncovered:
        raise SystemExit('New/missed local Kaggle tasks detected; no measurement until enrolment verified')


if __name__ == '__main__':
    main()
