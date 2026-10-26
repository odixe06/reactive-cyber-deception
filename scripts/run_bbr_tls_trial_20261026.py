"""Same-session CUBIC versus BBR scouting; each has matched and repeat control."""
from rcd.netexp.run_exp1_tls import run_one
from pathlib import Path

for method,extra in [('cubic_fq',''),('bbr_fq',' --bbr')]:
    root=Path('results/trial/exp1_tls')/f'{method}_20261026'
    for phase,rep,cfg in [('control',1,'exp1_tls_proxy_fast_ctrl.yaml'),('redirect',1,'exp1_tls_proxy_fast.yaml'),('control',2,'exp1_tls_proxy_fast_ctrl.yaml')]:
        run=run_one('h2',rep,45,root/phase,cfg,'exp1_tls_proxy.py --fq-source-only'+extra,16,False,False,True)
        if not (run/'meta.json').exists():
            raise RuntimeError(f'incomplete trial: {run}')
        if phase=='redirect' and not (run/'migrate.json').exists():
            raise RuntimeError(f'backend did not transfer: {run}')
