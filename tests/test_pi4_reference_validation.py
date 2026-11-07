"""Actual Pi4 reference recipes must match workers before CPU-budget calibration."""
from scripts.audits.validate_pi4_references_20261026 import ROOT, audit


def test_real_reference_pair_rejects_hidden_four_workers():
    result=audit(ROOT)
    assert result['valid'] is False
    assert [r['first_benchmark_threads'] for r in result['references']]==[4,1]


def test_reference_pair_accepts_matching_single_workers(tmp_path):
    reference=tmp_path/'reference';reference.mkdir()
    for label in ['1500','1800']:
        text=(ROOT/f'reference/pi4_{label}.txt').read_text()
        if label=='1500':text=text.replace('# Benchmark threads:      4','# Benchmark threads:      1',1)
        (reference/f'pi4_{label}.txt').write_text(text)
    assert audit(tmp_path)['valid'] is True
