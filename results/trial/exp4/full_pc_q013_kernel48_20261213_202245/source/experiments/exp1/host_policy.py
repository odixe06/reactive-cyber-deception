"""Read-only guard for the selected Exp1 host power and frequency configuration."""
import json
from pathlib import Path

POLICY_PATH = Path(__file__).with_name('host_policy.json')
CPU = Path('/sys/devices/system/cpu')
FIELDS = ('scaling_driver', 'scaling_governor', 'energy_performance_preference',
          'scaling_min_freq', 'scaling_max_freq', 'related_cpus', 'affected_cpus')


def capture_policy():
    return {'profile': Path('/sys/firmware/acpi/platform_profile').read_text().strip(),
            'no_turbo': (CPU / 'intel_pstate/no_turbo').read_text().strip(),
            'ac_online': Path('/sys/class/power_supply/ACAD/online').read_text().strip(),
            'policies': {str(n): {field: (CPU / f'cpu{n}/cpufreq' / field).read_text().strip()
                                  for field in FIELDS} for n in range(16)}}


def load_policy():
    return json.loads(POLICY_PATH.read_text())


def verify_host_policy(run, phase):
    actual, expected = capture_policy(), load_policy()
    (run / f'host_policy_{phase}.json').write_text(json.dumps(actual, indent=2) + '\n')
    if actual != expected:
        raise RuntimeError(f'Host power/frequency policy differs at {phase}; preserve attempt and inspect readback')
    return actual
