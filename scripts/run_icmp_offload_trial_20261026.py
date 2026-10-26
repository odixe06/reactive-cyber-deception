"""Matched Exp4 trials: move only ICMP background forwarding to OVS, retain IDS copies."""
from pathlib import Path
from rcd.netexp import run_exp1 as R

root=R.ROOT/'results/trial/exp4/icmp_offload_20261026'
for rep in range(1,4):
    modes=['control','treatment'] if rep%2 else ['treatment','control']
    for mode in modes:
        run=R.run_one('one','sat',rep,120,10,.005,root/mode,
                      extra_env={'CONTROLLER_CPU_PERIOD':'10000','CONTROLLER_CPU_QUOTA':'3000','CONTROLLER_MEM':'4g'},
                      sat_mode='ping',icmp_fastpath=mode=='treatment')
        if not (run/'meta.json').exists():
            raise RuntimeError(f'incomplete trial: {run}')
