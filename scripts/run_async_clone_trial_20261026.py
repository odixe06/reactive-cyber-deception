"""Three matched native pairs: keep victim serving during cold clone vs blocking."""
from pathlib import Path
from rcd.netexp.run_exp2 import ROOT, EXP2_GOLDEN, run_one

folder = ROOT / 'results/trial/exp2/async_no_honeydata_20261026'
for rep in range(1, 4):
    branches = ['blocking', 'async'] if rep % 2 else ['async', 'blocking']
    for mode in branches:
        run = run_one(mode, rep, 175, folder / mode, golden_image=EXP2_GOLDEN)
        if not (run / 'meta.json').exists():
            raise RuntimeError(f'incomplete trial: {run}')
