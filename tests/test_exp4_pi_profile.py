import pytest

from experiments.exp4 import pi_profile


def test_envelope_metrics_use_request_window(tmp_path):
    (tmp_path / "rtt_a1.csv").write_text("i,t_send\n0,0\n1,10\n2,12\n")
    rows = ["t,mem_current_mib,anon_mib,file_mib,cpu_usage_usec,cpu2_khz,cpu3_khz,cpu4_khz,cpu5_khz",
            "5,900,800,100,0,500000,500000,500000,500000",
            "10,100,60,40,1000000,500000,400000,400000,400000",
            "12,120,70,50,3000000,500000,500000,400000,400000"]
    (tmp_path / "pi_envelope.csv").write_text("\n".join(rows) + "\n")
    assert pi_profile.envelope_metrics(tmp_path) == {
        "envelope_mem_peak_mib": 120.0, "envelope_anon_peak_mib": 70.0,
        "envelope_cpu_pct_of_4cpus": 25.0, "pi_cpu_khz_max": 500000}


def test_policy_caps_only_pi_cpus(monkeypatch):
    base = {"policies": {str(n): {"scaling_max_freq": "3600000"} for n in range(16)}}
    monkeypatch.setattr(pi_profile, "load_policy", lambda: base)
    caps = {n: p["scaling_max_freq"] for n, p in pi_profile.expected_policy(600000)["policies"].items()}
    assert [n for n, v in caps.items() if v == "600000"] == ["2", "3", "4", "5"]


def test_exclusion_is_scoped_to_cohort_and_arm(tmp_path, monkeypatch):
    monkeypatch.setattr(pi_profile, "ROOT", tmp_path)
    root = tmp_path / "results/trial/exp4/cohort"
    run = root / "full/one_sat_r1"
    run.mkdir(parents=True)
    assert pi_profile.exclude_attempt(root, run, "housekeeping_cpu_guard") == 1
    target = tmp_path / "results/trial/exp4/runtime_exclusions/cohort/full/one_sat_r1_attempt01"
    assert (target / "exclusion.json").exists() and not run.exists()
