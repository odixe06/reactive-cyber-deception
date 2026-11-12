"""Observe policy and user-owned tracer; never write CPU settings or start load."""
import datetime
import hashlib
import json
from pathlib import Path
import sys
import time
sys.path.insert(0, str(Path.cwd()))
from experiments.exp1.host_policy import capture_policy, load_policy
from rcd.netexp.run_exp1 import cpu_package_temperature_sensor
root = Path(__file__).resolve().parent
trace = root.parent / 'frequency_writes.log'
baseline = (root.parent / 'probe3/trace_after_probe.log').read_text()
expected = load_policy()
started = time.monotonic()
reason = 'timeout_inconclusive'
latest = baseline
current = capture_policy()
while time.monotonic() - started < 3600:
    if not Path('/proc/332918/comm').exists() or Path('/proc/332918/comm').read_text().strip() != 'bpftrace':
        reason = 'collector_stopped'
        break
    latest = trace.read_text()
    if not latest.startswith(baseline):
        reason = 'trace_reset'
        break
    actual = {str(n): Path(f'/sys/devices/system/cpu/cpu{n}/cpufreq/scaling_max_freq').read_text().strip() for n in range(16)}
    differences = {n: {'expected': expected['policies'][n]['scaling_max_freq'], 'actual': value} for n, value in actual.items() if value != expected['policies'][n]['scaling_max_freq']}
    added = latest[len(baseline):]
    if differences or (' pid=' in added and ' value=' in added):
        reason = 'policy_drift' if differences else 'new_write_observed'
        break
    time.sleep(0.5)
current = capture_policy()
sensor = cpu_package_temperature_sensor()
result = {'reason': reason, 'observed_at': datetime.datetime.now().astimezone().isoformat(),
          'elapsed_seconds': time.monotonic() - started, 'expected_policy': expected,
          'actual_policy': current, 'new_trace_text': latest[len(baseline):] if latest.startswith(baseline) else None,
          'package_temp_millideg': sensor.read_text().strip() if sensor else None,
          'official_resumed': False, 'writes_are_entry_attempts': True,
          'watch_script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
(root / 'trace_at_observation.log').write_text(latest)
(root / 'observation.json').write_text(json.dumps(result, indent=2) + '\n')
print('FREQUENCY_PASSIVE_OBSERVATION_COMPLETE ' + reason, flush=True)
