import subprocess

import pytest

from rcd.netexp import run_exp2


@pytest.mark.parametrize("mode,golden,expected", [
    ("blocking", None, "/work/lab/images/victim-no-honeydata.qcow2"),
    ("blocking_ack", None, "/work/lab/images/victim-no-honeydata.qcow2"),
    ("blocking", "/work/lab/images/victim-golden.qcow2", "/work/lab/images/victim-golden.qcow2"),
    ("honeydata", None, None),
])
def test_exp2_selects_image_without_disabling_honeydata_demo(tmp_path, monkeypatch, mode, golden, expected):
    calls = []
    monkeypatch.setattr(run_exp2, "ROOT", tmp_path)
    configs = []
    monkeypatch.setattr(run_exp2, "start_stack", lambda run, env, services: configs.append(env["RCD_CONFIG"]) or True)

    class Monitor:
        def __init__(self, path):
            self.stop = self

        def start(self):
            pass

        def set(self):
            pass

    def shell(command, *args, **kwargs):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(run_exp2, "HostMonitor", Monitor)
    monkeypatch.setattr(run_exp2, "sh", shell)
    run_exp2.run_one(mode, 1, 125, tmp_path / "runs", golden_image=golden)
    command = next(c for c in calls if "/work/lab/exp2.py" in c)
    if expected is None:
        assert "RCD_GOLDEN_IMAGE" not in command
    else:
        assert f"-e RCD_GOLDEN_IMAGE={expected}" in command
    assert "--count 125" in command
    assert configs == [run_exp2.CONFIG[mode]]
