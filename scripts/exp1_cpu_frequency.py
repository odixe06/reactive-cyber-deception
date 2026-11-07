#!/usr/bin/env python3
"""Trial frequency ceilings on reserved CPUs2-7; root apply/restore, read-only plan."""
import argparse
import copy
import json
import os
from pathlib import Path
import stat
import subprocess
import time

CPU = Path('/sys/devices/system/cpu')
STATE = Path('/run/rcd-exp1-cpu-frequency.json')
BOOT = Path('/proc/sys/kernel/random/boot_id')
PROFILE = Path('/sys/firmware/acpi/platform_profile')
LAB = set(range(2, 8))
MAX_KHZ = 4000000
FIELDS = ('scaling_driver', 'scaling_governor', 'energy_performance_preference',
          'scaling_min_freq', 'scaling_max_freq', 'related_cpus', 'affected_cpus')


def cpus(text):
    result = set()
    for part in text.replace(',', ' ').split():
        ends = [int(x) for x in part.split('-')]
        result.update(range(ends[0], ends[-1] + 1))
    return result


def snapshot():
    return {'boot_id': BOOT.read_text().strip(), 'profile': PROFILE.read_text().strip(),
            'no_turbo': (CPU / 'intel_pstate/no_turbo').read_text().strip(),
            'policies': {str(n): {f: (CPU / f'cpu{n}/cpufreq' / f).read_text().strip()
                                  for f in FIELDS} for n in range(16)}}


def validate_layout(before):
    for n in LAB:
        policy = before['policies'][str(n)]
        groups = [cpus(policy[f]) for f in ('related_cpus', 'affected_cpus')]
        groups.append(cpus((CPU / f'cpu{n}/topology/thread_siblings_list').read_text()))
        if policy['scaling_driver'] != 'intel_pstate' or any(n not in g or not g <= LAB for g in groups):
            raise RuntimeError(f'CPU{n} policy or physical sibling crosses reserved lab boundary')


def target(before, maximum_khz=MAX_KHZ):
    validate_layout(before)
    if before['profile'] != 'performance':
        raise RuntimeError('Expected platform Performance')
    after = copy.deepcopy(before)
    for n in LAB:
        policy = after['policies'][str(n)]
        if (policy['scaling_governor'] != 'powersave'
                or not int(policy['scaling_min_freq']) <= maximum_khz <= int(policy['scaling_max_freq'])):
            raise RuntimeError(f'CPU{n} governor or frequency bounds differ')
        policy['scaling_max_freq'] = str(maximum_khz)
    return after


def set_maximum(values):
    for n in sorted(LAB):
        (CPU / f'cpu{n}/cpufreq/scaling_max_freq').write_text(
            values['policies'][str(n)]['scaling_max_freq'] + '\n')


def differences(expected, actual, prefix=''):
    if isinstance(expected, dict) and isinstance(actual, dict):
        result = {}
        for key in sorted(expected.keys() | actual.keys()):
            result.update(differences(expected.get(key), actual.get(key),
                                      f'{prefix}.{key}' if prefix else key))
        return result
    return {} if expected == actual else {prefix: {'expected': expected, 'actual': actual}}


def wait_for_readback(expected, lab_max_only=False):
    """Allow delayed lab maximums, require 250ms stable readback within 2s."""
    lab_fields = {f'policies.{n}.scaling_max_freq' for n in LAB}
    deadline = time.monotonic() + 2
    matching_since = None
    while True:
        actual = snapshot()
        delta = differences(expected, actual)
        if lab_max_only:
            delta = {key: value for key, value in delta.items() if key in lab_fields}
        now = time.monotonic()
        if not delta:
            matching_since = now if matching_since is None else matching_since
            if now - matching_since >= .25 and now <= deadline:
                return actual
        else:
            matching_since = None
        if any(key not in lab_fields for key in delta) or now >= deadline:
            raise RuntimeError('Policy readback differs or did not stabilize within 2s: '
                               + json.dumps(delta, sort_keys=True))
        time.sleep(.05)


def change(before, after):
    try:
        set_maximum(after)
        wait_for_readback(after)
    except BaseException:
        set_maximum(before)
        try:
            wait_for_readback(before, lab_max_only=True)
        except RuntimeError as error:
            raise RuntimeError('Rollback readback failed; keep root snapshot for recovery: '
                               + str(error)) from error
        raise


def load_saved():
    info = STATE.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
        raise RuntimeError('Restore state must be root-owned regular file without group/other writes')
    return json.loads(STATE.read_text())


def retarget(before, maximum_khz):
    saved=load_saved()
    if before!=saved['applied']:
        raise RuntimeError('Current policy differs from saved applied state; inspect before retarget')
    after=target(saved['before'],maximum_khz)
    temporary=STATE.with_name(STATE.name+f'.{os.getpid()}.tmp')
    change(before,after)
    try:
        fd=os.open(temporary,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,'w') as fh:
            json.dump({'before':saved['before'],'applied':after},fh,indent=2)
            fh.flush();os.fsync(fh.fileno())
        os.replace(temporary,STATE)
    except BaseException:
        change(after,before)
        raise
    finally:
        temporary.unlink(missing_ok=True)
    print(f'CPU2-7 ceiling={maximum_khz/1e6:.1f}GHz; original restore snapshot preserved')


def probe(before):
    """Diagnose failed apply once, always restore; no measured workload."""
    saved = load_saved()
    delta = differences(saved['before'], before)
    if delta:
        raise RuntimeError('Failed-apply snapshot differs from current baseline: ' + json.dumps(delta))
    after = target(before)
    receipt = STATE.with_name(f'rcd-exp1-cpu-frequency-probe-{time.time_ns()}.json')
    fd = os.open(receipt, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
    report = {'before': before, 'expected': after, 'workload_started': False}
    with os.fdopen(fd, 'w') as fh:
        try:
            set_maximum(after)
            report['immediate'] = snapshot()
            time.sleep(.25)
            report['settled'] = snapshot()
            report['immediate_diff'] = differences(after, report['immediate'])
            report['settled_diff'] = differences(after, report['settled'])
        except BaseException as error:
            report['error'] = f'{type(error).__name__}: {error}'
            raise
        finally:
            try:
                set_maximum(before)
                report['restored'] = snapshot()
                report['restore_diff'] = differences(before, report['restored'])
            finally:
                json.dump(report, fh, indent=2)
                fh.flush()
                os.fsync(fh.fileno())
                print('Probe receipt: ' + str(receipt), flush=True)
    print(json.dumps({k: v for k, v in report.items() if k.endswith('_diff')}, indent=2))
    if report['restore_diff']:
        raise RuntimeError('Probe baseline readback differs; original root snapshot retained')
    STATE.unlink()
    print('PROBE_RESTORED_BASELINE; stale apply snapshot cleared; no workload run')


def require_idle_lock():
    for unit, expected in [('rcd.slice', '2-7'), ('system.slice', '0-1,8-15'),
                           ('user.slice', '0-1,8-15'), ('init.scope', '0-1,8-15')]:
        if Path(f'/sys/fs/cgroup/{unit}/cpuset.cpus.effective').read_text().strip() != expected:
            raise RuntimeError('CPU lock not active; run lock_cpus.sh with stack stopped')
    records = json.loads(subprocess.check_output(
        ['docker', 'inspect', 'rcd-controller', 'rcd-ids', 'rcd-lab'], text=True))
    if any(r['State']['Running'] for r in records):
        raise RuntimeError('Measured stack must already be stopped; no automatic stop')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['plan', 'apply', 'restore', 'probe', 'retarget'])
    parser.add_argument('--max-mhz',type=int,choices=[3400,3600,3800,3900,4000],default=4000)
    args = parser.parse_args()
    before = snapshot()
    if args.action == 'plan':
        target(before,args.max_mhz*1000)
        print(json.dumps({'writes': {f'cpu{n}/cpufreq/scaling_max_freq':
                          [before['policies'][str(n)]['scaling_max_freq'], str(args.max_mhz*1000)]
                          for n in sorted(LAB)}, 'state': str(STATE), 'read_only': True}, indent=2))
        return
    if os.geteuid() != 0:
        raise SystemExit('Root required; use sudo. No Docker privilege workaround.')
    require_idle_lock()
    validate_layout(before)
    if args.action == 'retarget':
        retarget(before,args.max_mhz*1000)
    elif args.action == 'probe':
        probe(before)
    elif args.action == 'apply':
        after = target(before,args.max_mhz*1000)
        fd = os.open(STATE, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, 'w') as fh:
            json.dump({'before': before, 'applied': after}, fh, indent=2)
            fh.flush()
            os.fsync(fh.fileno())
        change(before, after)
        print(f'CPU2-7 maximum={args.max_mhz/1000:.1f}GHz; full policy readback stable >=250ms; snapshot retained at ' + str(STATE))
        print('Restore with: sudo python3 scripts/exp1_cpu_frequency.py restore')
    else:
        saved = load_saved()
        if saved['before']['boot_id'] != before['boot_id']:
            raise RuntimeError('Boot changed; refuse stale restore')
        after = copy.deepcopy(before)
        for n in LAB:
            value = saved['before']['policies'][str(n)]['scaling_max_freq']
            if int(value) < int(before['policies'][str(n)]['scaling_min_freq']):
                raise RuntimeError('Current minimum exceeds saved maximum')
            after['policies'][str(n)]['scaling_max_freq'] = value
        change(before, after)
        STATE.unlink()
        print('Original maximums restored on CPU2-7; all other policies preserved')


if __name__ == '__main__':
    main()
