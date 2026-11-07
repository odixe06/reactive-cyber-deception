from pathlib import Path

from experiments.exp1 import run as study
from rcd.netexp import run_exp1


def sensors(tmp_path, monkeypatch, include_cpu=True):
    zones = [('thermal_zone10', 'iwlwifi_1', '39000')]
    if include_cpu:
        zones.append(('thermal_zone9', 'x86_pkg_temp', '72000'))
    for name, kind, value in zones:
        zone = tmp_path / 'sys/class/thermal' / name
        zone.mkdir(parents=True)
        (zone / 'type').write_text(kind)
        (zone / 'temp').write_text(value)
    mapped = lambda name: tmp_path / str(name).lstrip('/')
    monkeypatch.setattr(study, 'Path', mapped)
    monkeypatch.setattr(run_exp1, 'Path', mapped)


def test_platform_records_cpu_temperature_instead_of_wifi(tmp_path, monkeypatch):
    sensors(tmp_path, monkeypatch)
    state = study.platform_state()
    assert state['package_temp_millideg'] == '72000'


def test_platform_missing_cpu_sensor_is_unknown_instead_of_wifi(tmp_path, monkeypatch):
    sensors(tmp_path, monkeypatch, include_cpu=False)
    assert study.platform_state()['package_temp_millideg'] is None


def test_labelled_coretemp_package_preferred_over_numbered_thermal_zone(tmp_path, monkeypatch):
    sensors(tmp_path, monkeypatch)
    device = tmp_path / 'sys/class/hwmon/hwmon7'
    device.mkdir(parents=True)
    (device / 'name').write_text('coretemp')
    (device / 'temp1_label').write_text('Package id 0')
    (device / 'temp1_input').write_text('83000')
    assert study.platform_state()['package_temp_millideg'] == '83000'
