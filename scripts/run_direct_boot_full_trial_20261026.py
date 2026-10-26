"""Three paired full Exp2 runs after successful five-pair boot-only trial."""
import argparse
from pathlib import Path
from rcd.netexp.run_exp2 import ROOT,EXP2_GOLDEN,run_one
ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument('--out',type=Path,default=ROOT/'results/trial/exp2/direct_kernel_20261026/full')
root=ap.parse_args().out
for rep in range(1,4):
    for mode in (['control','treatment'] if rep%2 else ['treatment','control']):
        run=run_one('blocking',rep,125,root/mode,golden_image=EXP2_GOLDEN,
                    direct_boot_dir='/work/lab/images/exp2-direct-boot' if mode=='treatment' else None)
        if not (run/'meta.json').exists():raise RuntimeError(f'incomplete: {run}')
