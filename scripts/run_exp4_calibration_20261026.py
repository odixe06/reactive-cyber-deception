"""Native Exp4 trials: measure resource scopes and shorten CFS period without adding load padding."""

from rcd.netexp import run_exp1 as R
from rcd.netexp.resource_scopes import ScopeMonitor

ROOT = R.ROOT / 'results/trial/exp4/native_calibration_20261026'
active = {}
start_stack = R.start_stack



def monitored_start(run, env):
    ok = start_stack(run, env)
    if ok:
        monitor = ScopeMonitor(run)
        active[str(run)] = monitor
        monitor.start()
    return ok


R.start_stack = monitored_start
cases = [('baseline_10ms', 10000, 3000, 25, 'nosat'),
         ('short_period', 3334, 1000, 25, 'nosat'),
         ('baseline_10ms', 10000, 3000, 25, 'sat'),
         ('short_period', 3334, 1000, 25, 'sat'),
         ('short_period_preload40', 3334, 1000, 40, 'sat')]
try:
    for name, period, quota, preload, env_name in cases:
        env = {'CONTROLLER_CPU_PERIOD': str(period), 'CONTROLLER_CPU_QUOTA': str(quota),
               'CONTROLLER_MEM': '4g'}
        run = R.run_one('one', env_name, 1, 120, 10, 0, ROOT / name,
                        extra_env=env, sat_preload=preload)
        monitor = active.pop(str(run), None)
        if monitor:
            monitor.stop_event.set()
            monitor.join()
        if not (run / 'meta.json').exists():
            raise RuntimeError(f'incomplete trial: {run}')
finally:
    for monitor in active.values():
        monitor.stop_event.set()
        monitor.join()
