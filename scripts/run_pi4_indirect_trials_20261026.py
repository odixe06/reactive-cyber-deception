"""Paired Exp4 sensitivity at two CPU budgets derived from public Pi4 single-thread ratings.
No real Pi, no GHz emulation; each profile is a separate trial cohort.
"""
import json
import subprocess
from scripts.validate_pi4_references_20261026 import audit
from pathlib import Path
from rcd.netexp import run_exp1 as R
from rcd.netexp.resource_scopes import ScopeMonitor

calibration=R.ROOT/'results/trial/exp4/pi4_indirect_calibration_20261026/calibration.json'
if not audit(calibration.parent)['valid']:
    raise SystemExit('Reference worker count differs; network surrogate campaign rejected.')
profiles=json.loads(calibration.read_text())['profiles']
assert set(profiles)=={'1500','1800'}
assert all(p['aggregate_within_5pct'] for p in profiles.values())
monitors={};original_start=R.start_stack

def start(folder,env):
    ok=original_start(folder,env)
    if ok:
        inspected=json.loads(subprocess.check_output(['docker','inspect','rcd-controller','rcd-lab','rcd-ids'],text=True))
        limits={n['Name']:{k:n['HostConfig'][k] for k in ['CpusetCpus','CpuPeriod','CpuQuota','Memory','MemorySwap']} for n in inspected}
        (folder/'role_limits.json').write_text(json.dumps(limits,indent=2))
        assert limits['/rcd-controller']['CpusetCpus']=='8'
        assert limits['/rcd-controller']['CpuPeriod']==10000
        assert limits['/rcd-controller']['CpuQuota'] in [p['quota_us'] for p in profiles.values()]
        assert limits['/rcd-lab']['CpusetCpus']==limits['/rcd-ids']['CpusetCpus']=='12-15'
        assert limits['/rcd-controller']['Memory']==limits['/rcd-controller']['MemorySwap']==4*2**30
        monitor=ScopeMonitor(folder);monitor.start();monitors[str(folder)]=monitor
    return ok

R.start_stack=start
try:
    for rep in range(1,4):
        for regime in ['nosat','sat']:
            for label in (['1500','1800'] if rep%2 else ['1800','1500']):
                root=R.ROOT/f'results/trial/exp4/pi4_{label}_indirect_20261026'
                root.mkdir(parents=True,exist_ok=True)
                override=root/'compose.profile.yaml'
                override.write_text('services:\n  controller:\n    cpuset: "8"\n    cpu_period: 10000\n'
                    f'    cpu_quota: {profiles[label]["quota_us"]}\n    mem_limit: 4g\n    memswap_limit: 4g\n'
                    '  lab:\n    cpuset: "12-15"\n  ids:\n    cpuset: "12-15"\n')
                folder=R.run_one('one',regime,rep,120,10,0,root,
                    extra_env={'COMPOSE_FILE':f'compose.yaml:{override.relative_to(R.ROOT)}'},sat_mode='closed',sat_preload=25)
                monitor=monitors.pop(str(folder),None)
                if monitor:monitor.stop_event.set();monitor.join()
                if not (folder/'meta.json').exists():raise RuntimeError(f'Incomplete run: {folder}')
finally:
    R.start_stack=original_start
    for monitor in monitors.values():monitor.stop_event.set();monitor.join()
