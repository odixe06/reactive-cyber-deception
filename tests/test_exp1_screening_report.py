import numpy as np
import pandas as pd

from experiments.exp1.report_screening import paired, wilson


def test_wilson_keeps_uncertainty_when_all_eight_observations_pass():
    lower, upper = wilson(8, 8)
    assert abs(lower-8/(8+1.959963984540054**2)) < 1e-12
    assert upper == 1
    assert wilson(0, 0) == (None, None)
    assert wilson(0, 8)[0] == 0


def test_paired_effects_do_not_compare_methods_across_boots():
    rows = []
    for cohort, base, effect in [('boot1', 10., -2.), ('boot2', 100., -1.)]:
        for rep in range(1, 5):
            for method, value in [('full', base), ('clock', base+effect)]:
                rows.append(dict(cohort=cohort, case='seq', env='nosat', echo=False,
                                 method=method, rep=rep, score=value, p99_minus_control_ms=0.))
    protocol = {'contrasts': [{'group': 'clock', 'candidate': 'clock', 'reference': 'full',
                               'primary': 'score', 'supporting': []}]}
    result = paired(pd.DataFrame(rows), protocol)
    effect = result[result.metric == 'score'].set_index('cohort')
    assert np.allclose(effect.loc[['boot1', 'boot2'], 'mean_candidate_minus_reference'], [-2, -1])
    assert effect.degenerate.all()  # A zero-width sample interval is labelled, not proof of certainty.
