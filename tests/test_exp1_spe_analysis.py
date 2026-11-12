import numpy as np
import pandas as pd
import pytest

from experiments.exp1_spe.content import classify
from experiments.exp1_spe.ks import control_null, detection_report, empirical_p, first_ipi, ks_pair
from experiments.exp1_spe.wire import ack_profile, modal_segments, retransmits


def test_first_ipi_needs_n_plus_one_packets_after_start():
    ticks = np.array([0, 10, 20, 40, 70])
    assert first_ipi(ticks, 10, 3).tolist() == [10, 20, 30]
    assert first_ipi(ticks, 20, 3) is None


def test_too_few_ipi_is_not_a_pass():
    assert ks_pair(None, np.arange(5)) == {"p": None, "d": None}


def test_modal_segments_split_ignores_client_and_empty_packets():
    df = pd.DataFrame({"c2s": [False, False, True, False, False, False],
                       "len": [1448, 1448, 9000, 0, 524, 524],
                       "t_ticks": [1, 2, 3, 4, 5, 6]})
    assert modal_segments(df, 5) == {"pre": 1448, "post": 524}
    assert modal_segments(df[df.len != 524], 99) == {"pre": 1448, "post": None}


def test_wrong_stack_sends_no_traffic(tmp_path, monkeypatch):
    from experiments.exp1_spe import run as spe

    manifest = tmp_path / "manifest.json"
    manifest.write_text('{"images": {}}')
    calls = []

    def bad_startup(*_):
        raise RuntimeError("Resource allocation changed")

    monkeypatch.setattr(spe, "ROOT", tmp_path)
    monkeypatch.setattr(spe, "EXP1_MANIFEST", manifest)
    monkeypatch.setattr(spe, "fresh_run_dir", lambda run: True)
    monkeypatch.setattr(spe, "start_stack", lambda run, env: True)
    monkeypatch.setattr(spe, "verify_startup", bad_startup)
    monkeypatch.setattr(spe, "verify_cpu_lock", lambda run: None)
    monkeypatch.setattr(spe, "sh", lambda *a, **k: calls.append(a))
    with pytest.raises(RuntimeError):
        spe.run_one("h2", 1, 60, tmp_path)
    assert calls == []


def test_missing_cpu_lock_sends_no_traffic(tmp_path, monkeypatch):
    from experiments.exp1_spe import run as spe

    manifest = tmp_path / "manifest.json"
    manifest.write_text('{"images": {}}')
    calls = []

    def no_lock(_):
        raise RuntimeError("CPU lock not active")

    monkeypatch.setattr(spe, "ROOT", tmp_path)
    monkeypatch.setattr(spe, "EXP1_MANIFEST", manifest)
    monkeypatch.setattr(spe, "fresh_run_dir", lambda run: True)
    monkeypatch.setattr(spe, "start_stack", lambda run, env: True)
    monkeypatch.setattr(spe, "verify_startup", lambda *_: None)
    monkeypatch.setattr(spe, "verify_cpu_lock", no_lock)
    monkeypatch.setattr(spe, "sh", lambda *a, **k: calls.append(a))
    with pytest.raises(RuntimeError):
        spe.run_one("h2", 1, 60, tmp_path)
    assert calls == []


def test_empirical_p_is_never_zero():
    assert empirical_p(9.0, np.array([1.0, 2.0, 3.0])) == 0.25
    assert empirical_p(2.0, np.array([1.0, 2.0, 3.0])) == 0.75


def correlated_run(rng, shift=0.0, n=700):
    """Autocorrelated IPI with a per-run level: independent-sample KS p-values are not valid here."""
    noise = np.zeros(n)
    for i in range(1, n):
        noise[i] = 0.9 * noise[i - 1] + rng.normal()
    ipi = 1000 + 40 * rng.normal() + 20 * noise + shift
    return np.cumsum(np.maximum(ipi, 1).astype(np.int64)), 0


def report(rng, shift):
    controls = [correlated_run(rng) for _ in range(12)]
    scores, nulls = [], []
    for i, (ticks, first) in enumerate(controls):
        redirect = correlated_run(rng, shift)[0]
        scores.append(ks_pair(first_ipi(redirect, 0), first_ipi(ticks, first))["d"])
        nulls.append(control_null(controls, 0, i))
    return scores, nulls


def test_empirical_null_holds_where_raw_ks_p_fails():
    rng = np.random.default_rng(20261106)
    controls = [correlated_run(rng) for _ in range(12)]
    samples = [first_ipi(t, c) for t, c in controls]
    raw = [ks_pair(a, b)["p"] for i, a in enumerate(samples) for b in samples[i + 1:]]
    assert np.mean(np.array(raw) <= 0.10) > 0.5
    assert detection_report(*report(rng, 0))["detection_rate"] <= 0.25
    assert detection_report(*report(rng, 400))["detection_rate"] >= 0.75


def test_ack_profile_counts_data_per_pure_ack_inside_window():
    df = pd.DataFrame({"t": [10.0, 10.1, 10.2, 10.3, 16.0],
                       "c2s": [True, True, False, False, True], "len": [100, 100, 0, 50, 100]})
    out = ack_profile(df, [(10.2, 0.15), (99.0, 9.0)], 10.0)
    assert out["0-5s"] == {"data_per_ack": 2.0, "delay_ms_p50": 150.0, "delay_ms_p90": 150.0}
    assert out["5-20s"] == {"data_per_ack": None, "delay_ms_p50": None, "delay_ms_p90": None}


def test_retransmits_count_resegmented_data_and_survive_seq_wrap():
    wrap = 2**32 - 1500
    seq = [wrap, wrap + 1000 - 2**32 + 2**32, (wrap + 2000) % 2**32, (wrap + 1500) % 2**32]
    df = pd.DataFrame({"t": [1.0, 2.0, 3.0, 4.0], "c2s": [True] * 4, "seq": seq, "len": [1000, 1000, 1000, 500]})
    assert retransmits(df, True, 0) == {"retrans": 1, "pct": 25.0}
    assert retransmits(df, True, 0, 3.5) == {"retrans": 0, "pct": 0.0}


def test_retransmits_do_not_count_unseen_bytes_arriving_out_of_order():
    df = pd.DataFrame({"t": [1.0, 2.0, 3.0, 4.0], "c2s": [False] * 4,
                       "seq": [1000, 3000, 2000, 2500], "len": [1000, 1000, 1000, 1000]})
    assert retransmits(df, False, 0, 3.5) == {"retrans": 0, "pct": 0.0}
    assert retransmits(df, False, 0) == {"retrans": 1, "pct": 25.0}


def test_classify_splits_content_at_handover_and_keeps_failures():
    rows = [{"t_request": "1", "status": "200", "sha256": "r"}, {"t_request": "5", "status": "200", "sha256": "h"},
            {"t_request": "6", "status": "200", "sha256": "mix"}, {"t_request": "7", "status": "200", "sha256": "r"},
            {"t_request": "8", "status": "StreamReset", "sha256": ""}]
    out = classify(rows, "r", "h", 3.0)
    assert (out["ok"], out["failed"]) == (4, 1)
    assert out["before"] == {"real": 1, "honey": 0, "other": 0}
    assert out["after"] == {"real": 1, "honey": 1, "other": 1}
