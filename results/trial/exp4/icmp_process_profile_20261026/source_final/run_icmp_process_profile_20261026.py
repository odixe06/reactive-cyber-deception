"""Three-arm diagnostic: process CPU, same configured ICMP interval, real rate retained."""
import csv
import os
import threading
import time
from pathlib import Path
from rcd.netexp import run_exp1 as R
from rcd.netexp.resource_scopes import ScopeMonitor

ROOT = R.ROOT / 'results/trial/exp4/icmp_process_profile_20261026'
class Processes(threading.Thread):
    def __init__(self, folder, scope):
        super().__init__(daemon=True)
        self.folder, self.scope, self.stop = folder, scope, threading.Event()
    def run(self):
        ticks = os.sysconf('SC_CLK_TCK')
        with (self.folder / 'process_samples.csv').open('w', newline='') as fh:
            writer = csv.writer(fh)
            writer.writerow(['t','role','pid','start_ticks','name','user_s','system_s'])
            while not self.stop.is_set():
                for role, path in self.scope.paths.items():
                    try:
                        pids = (path / 'cgroup.procs').read_text().split()
                    except OSError:
                        continue
                    for pid in pids:
                        try:
                            raw = Path(f'/proc/{pid}/stat').read_text()
                            end = raw.rindex(')'); fields = raw[end+2:].split()
                            writer.writerow([time.time(), role, pid, fields[19], raw[raw.index('(')+1:end],
                                             int(fields[11])/ticks, int(fields[12])/ticks])
                        except (OSError, ProcessLookupError):
                            continue
                fh.flush(); self.stop.wait(.5)

original_sh = R.sh
def sh(cmd, env=None, **kwargs):
    if "python3 /work/lab/exp1.py" in cmd:
        cmd = cmd.replace("--sat-mode flood", "--sat-mode flood --sat-payload 56")
    return original_sh(cmd, env, **kwargs)
R.sh = sh
original = R.start_stack
monitors = {}
def start(folder, env):
    ok = original(folder, env)
    if ok:
        scope = ScopeMonitor(folder); processes = Processes(folder, scope)
        scope.start(); processes.start(); monitors[str(folder)] = (scope, processes)
    return ok
R.start_stack = start
try:
    orders = [('control','cache_ping','cache_hping'), ('cache_ping','cache_hping','control'),
              ('cache_hping','control','cache_ping')]
    for rep, order in enumerate(orders, 1):
        for mode in order:
            folder = R.run_one('one','sat',rep,120,10,.005,ROOT / mode,
                extra_env={'CONTROLLER_CPU_PERIOD':'10000','CONTROLLER_CPU_QUOTA':'3000',
                           'CONTROLLER_MEM':'4g','RCD_CONFIG':'exp1.yaml' if mode == 'control' else 'exp1_icmp_cache.yaml'},
                sat_mode='flood' if mode == 'cache_hping' else 'ping')
            pair = monitors.pop(str(folder), ())
            for monitor in pair:
                (monitor.stop_event if isinstance(monitor, ScopeMonitor) else monitor.stop).set()
                monitor.join()
            if not (folder / 'meta.json').exists():
                raise RuntimeError(f'Incomplete run: {folder}')
finally:
    R.start_stack = original
    R.sh = original_sh
    for pair in monitors.values():
        for monitor in pair:
            (monitor.stop_event if isinstance(monitor, ScopeMonitor) else monitor.stop).set()
            monitor.join()
