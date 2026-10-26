"""Exp4 cache learned ICMP flows, with cgroup costs for controller, IDS and lab."""
import subprocess
import time
from rcd.netexp import run_exp1 as R
from rcd.netexp.resource_scopes import ScopeMonitor

root=R.ROOT/'results/trial/exp4/reactive_icmp_cache_20261026'
if not (R.ROOT/'controller/config/exp1_icmp_cache.yaml').exists():
    raise RuntimeError('Prototype not installed; follow trial README before running.')
monitors={};original_start=R.start_stack;original_sh=R.sh

def capture_stop(cmd,env=None,**kwargs):
    if cmd=='docker compose stop controller ids' and env and env.get('RUN_DIR'):
        run=R.ROOT/env['RUN_DIR']
        signal=subprocess.run(['docker','exec','rcd-ids','kill','-USR1','1'],capture_output=True,text=True,timeout=10)
        (run/'ids_stats_signal.log').write_text(signal.stdout+signal.stderr+f'\nexit={signal.returncode}\n')
        time.sleep(.5)  # after workload, before container stops; no timing samples depend on this
        logs=subprocess.run(['docker','logs','rcd-ids'],capture_output=True,text=True,timeout=10)
        (run/'ids_stats.log').write_text(logs.stdout+logs.stderr)
    return original_sh(cmd,env,**kwargs)

def start(run,env):
    ok=original_start(run,env)
    if ok:
        monitors[str(run)]=ScopeMonitor(run);monitors[str(run)].start()
    return ok

R.start_stack=start
R.sh=capture_stop
try:
    orders=[['control','proactive','treatment'],['proactive','treatment','control'],['treatment','control','proactive']]
    for rep in range(1,4):
        for mode in orders[rep-1]:
            run=R.run_one('one','sat',rep,120,10,.005,root/mode,
                         extra_env={'CONTROLLER_CPU_PERIOD':'10000','CONTROLLER_CPU_QUOTA':'3000','CONTROLLER_MEM':'4g',
                                    'RCD_CONFIG':'exp1_icmp_cache.yaml' if mode=='treatment' else 'exp1.yaml'},
                         sat_mode='ping',icmp_fastpath=mode=='proactive')
            monitor=monitors.pop(str(run),None)
            if monitor:monitor.stop_event.set();monitor.join()
            if not (run/'meta.json').exists():raise RuntimeError(f'incomplete: {run}')
finally:
    for monitor in monitors.values():monitor.stop_event.set();monitor.join()
    R.start_stack=original_start;R.sh=original_sh
