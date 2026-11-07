"""Requested exact must never be mislabeled when SciPy falls back numerically."""
import warnings
from types import SimpleNamespace

from scripts.audits import audit_fresh_h2_ks_20261027 as audit


def test_exact_fallback_is_reported_without_changing_returned_value(monkeypatch):
    expected=SimpleNamespace(statistic=.01,pvalue=.999)

    def fallback(a,b,**kwargs):
        assert kwargs=={'method':'exact','alternative':'two-sided'}
        warnings.warn('ks_2samp: Exact calculation unsuccessful. Switching to method=asymp.',RuntimeWarning)
        return expected

    monkeypatch.setattr(audit,'ks_2samp',fallback)
    result,metadata=audit.requested_exact([1,2],[1,3])
    assert result is expected
    assert metadata['actual_method']=='asymp'
    assert 'Switching' in metadata['numerical_warnings']


def test_regular_exact_is_labeled_exact():
    result,metadata=audit.requested_exact([1,2,3],[4,5,6])
    assert result.statistic==1
    assert metadata=={'actual_method':'exact','numerical_warnings':'[]'}
