"""Exp4 cache learned ICMP flows, with cgroup costs for controller, IDS and lab."""
from rcd.netexp import run_exp1 as R
from rcd.netexp.resource_scopes import ScopeMonitor

root=R.ROOT/'results/trial/exp4/reactive_icmp_cache_20261026'
if not (R.ROOT/'controller/config/exp1_icmp_cache.yaml').exists():
    raise RuntimeError('Prototype not installed; follow trial README before running.')
monitors={};original_start=R.start_stack

def start(run,env):
    ok=original_start(run,env)
    if ok:
        monitors[str(run)]=ScopeMonitor(run);monitors[str(run)].start()
    return ok

R.start_stack=start
try:
    for rep in range(1,4):
        for mode in (['control','treatment'] if rep%2 else ['treatment','control']):
            run=R.run_one('one','sat',rep,120,10,.005,root/mode,
                         extra_env={'CONTROLLER_CPU_PERIOD':'10000','CONTROLLER_CPU_QUOTA':'3000','CONTROLLER_MEM':'4g',
                                    'RCD_CONFIG':'exp1_icmp_cache.yaml' if mode=='treatment' else 'exp1.yaml'},sat_mode='ping')
            monitor=monitors.pop(str(run),None)
            if monitor:monitor.stop_event.set();monitor.join()
            if not (run/'meta.json').exists():raise RuntimeError(f'incomplete: {run}')
finally:
    for monitor in monitors.values():monitor.stop_event.set();monitor.join()
