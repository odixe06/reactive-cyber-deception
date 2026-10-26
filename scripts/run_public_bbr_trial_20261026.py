"""CUBIC/public-only BBR: fixed public TCP pacing without altering restored backend CC."""
from pathlib import Path
from rcd.netexp.run_exp1_tls import run_one

root = Path('results/trial/exp1_tls/public_bbr_20261026')
for method, extra in [('cubic',''), ('public_bbr',' --bbr-public-only')]:
    for phase, rep, config in [('control',1,'exp1_tls_proxy_fast_ctrl.yaml'),
                               ('redirect',1,'exp1_tls_proxy_fast.yaml'),
                               ('control',2,'exp1_tls_proxy_fast_ctrl.yaml')]:
        run = run_one('h2',rep,45,root/method/phase,config,
                      'exp1_tls_proxy.py --fq-source-only'+extra,16,False,False,True)
        if not (run/'meta.json').exists():
            raise RuntimeError(f'Incomplete: {run}')
        if phase == 'redirect' and not (run/'migrate.json').exists():
            raise RuntimeError(f'No backend migration evidence: {run}')
