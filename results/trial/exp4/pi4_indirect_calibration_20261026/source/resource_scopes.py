"""Read-only cgroup scope sampler for matched resource trials."""
import csv
import json
import subprocess
import threading
import time
from pathlib import Path


class ScopeMonitor(threading.Thread):
    def __init__(self, run):
        super().__init__(daemon=True)
        self.stop_event = threading.Event()
        self.run_dir, self.paths = run, {}
        metadata = {'cpu_unit': 'usage_usec raw; one host core, not whole-Pi percent', 'roles': {}}
        inspected = json.loads(subprocess.check_output(
            ['docker', 'inspect', 'rcd-controller', 'rcd-ids', 'rcd-lab']))
        for node in inspected:
            role = node['Name'].removeprefix('/rcd-')
            pid, cfg = node['State']['Pid'], node['HostConfig']
            info = {'pid': pid, 'docker_cpu_period': cfg['CpuPeriod'],
                    'docker_cpu_quota': cfg['CpuQuota'], 'docker_memory_limit': cfg['Memory']}
            try:
                line = next(l for l in Path(f'/proc/{pid}/cgroup').read_text().splitlines() if l.startswith('0::'))
                scope = Path('/sys/fs/cgroup') / line.split('::', 1)[1].lstrip('/')
                self.paths[role] = scope
                info['cgroup'] = str(scope)
                info['limits'] = {name: (scope / name).read_text().strip()
                                  for name in ['cpu.max', 'cpu.max.burst', 'memory.max'] if (scope / name).exists()}
                info['ancestors_cpu_max'] = {str(p): (p / 'cpu.max').read_text().strip()
                                            for p in scope.parents if (p / 'cpu.max').exists()}
            except (OSError, StopIteration) as exc:
                info['scope_error'] = type(exc).__name__
            metadata['roles'][role] = info
        (run / 'resource_scopes.json').write_text(json.dumps(metadata, indent=2))

    def run(self):
        with (self.run_dir / 'scope_samples.csv').open('w', newline='') as fh:
            writer = csv.writer(fh)
            writer.writerow(['t', 'role', 'usage_usec', 'nr_periods', 'nr_throttled',
                             'throttled_usec', 'memory_current'])
            while not self.stop_event.is_set():
                for role, path in self.paths.items():
                    try:
                        stat = dict(line.split() for line in (path / 'cpu.stat').read_text().splitlines())
                        writer.writerow([time.time(), role, *(stat.get(k, '') for k in
                            ['usage_usec', 'nr_periods', 'nr_throttled', 'throttled_usec']),
                            (path / 'memory.current').read_text().strip()])
                    except OSError:
                        pass  # stopped container; retain samples already collected
                fh.flush()
                self.stop_event.wait(.5)
