"""Quiet-console screen, then combined direct/quiet boot on ACK-safe Exp2 if screen passes."""
import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path

from rcd.netexp.run_exp2 import EXP2_GOLDEN,ROOT,run_one

TRIAL=ROOT/'results/trial/exp2/quiet_console_20261027'
DIRECT=ROOT/'lab/images/exp2-direct-boot'


def prepare():
    boot=TRIAL/'raw/boot';boot.mkdir(parents=True,exist_ok=True)
    for name in ['vmlinuz','initrd.img']:
        target=boot/name
        if not target.exists():target.symlink_to(os.path.relpath(DIRECT/name,boot))
    original=(DIRECT/'cmdline').read_text().strip()
    quiet=' '.join(x for x in original.split() if not x.startswith('earlyprintk='))
    quiet+=' quiet loglevel=3 systemd.show_status=0 rd.systemd.show_status=0\n'
    (boot/'cmdline').write_text(quiet)
    (TRIAL/'quiet_cmdline.txt').write_text(quiet)
    snapshot=TRIAL/'source';snapshot.mkdir(exist_ok=True)
    paths=[Path(__file__),ROOT/'lab/clone_manager.py',ROOT/'lab/exp2_boot_bench.py',ROOT/'lab/exp2.py',
           ROOT/'rcd/netexp/run_exp2.py',ROOT/'controller/config/exp2_blocking_ack.yaml']
    hashes={}
    for p in paths:(snapshot/p.name).write_bytes(p.read_bytes());hashes[str(p.relative_to(ROOT))]=hashlib.sha256(p.read_bytes()).hexdigest()
    for p in [DIRECT/'vmlinuz',DIRECT/'initrd.img',DIRECT/'cmdline',ROOT/EXP2_GOLDEN.removeprefix('/work/')]:
        with p.open('rb') as fh:hashes[str(p.relative_to(ROOT))]=hashlib.file_digest(fh,'sha256').hexdigest()
    (TRIAL/'source_manifest.json').write_text(json.dumps(hashes,indent=2))
    return '/work/'+str(boot.relative_to(ROOT))


def screen():
    import numpy as np
    groups={mode:[json.loads((TRIAL/f'boot_only/{mode}/r{r}/boot_r1.json').read_text()) for r in range(1,6)] for mode in ['serial','quiet']}
    a,b=[np.array([r['kpi2_ready_s'] for r in groups[m]]) for m in ['serial','quiet']]
    wins=int(np.sum(b<a));gain=float(1-np.median(b)/np.median(a))
    result={'wins':wins,'paired_deltas_s':list(map(float,b-a)),'median_reduction_fraction':gain,
            'eligible_for_full':bool(wins>=4 and gain>=.10),
            'note':'Prespecified screening criterion, not a paper threshold. Full comparison uses ACK-safe BIOS versus direct+quiet.'}
    (TRIAL/'screen.json').write_text(json.dumps(result,indent=2));print(result,flush=True)
    return result['eligible_for_full']


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--stage',choices=['boot','full'],required=True)
    stage=ap.parse_args().stage;TRIAL.mkdir(parents=True,exist_ok=True)
    os.environ.update(CONTROLLER_CPU_QUOTA='0',CONTROLLER_CPU_PERIOD='100000',CONTROLLER_MEM='0')
    quiet=prepare()
    subprocess.run(['docker','compose','up','-d','--no-build','lab'],check=True)
    if stage=='boot':
        for rep in range(1,6):
            for mode in (['serial','quiet'] if rep%2 else ['quiet','serial']):
                out=TRIAL/f'boot_only/{mode}/r{rep}'
                if (out/'boot_r1.json').exists():continue
                out.mkdir(parents=True,exist_ok=True)
                boot_dir='/work/lab/images/exp2-direct-boot' if mode=='serial' else quiet
                cmd=['docker','exec','-e',f'RCD_GOLDEN_IMAGE={EXP2_GOLDEN}','-e',f'RCD_VM_DIRECT_BOOT={boot_dir}',
                     'rcd-lab','python3','/work/lab/exp2_boot_bench.py','--reps','1','--out','/work/'+str(out.relative_to(ROOT))]
                run=subprocess.run(cmd,capture_output=True,text=True,timeout=240)
                (out/'command.log').write_text(run.stdout+run.stderr)
                subprocess.run(['docker','exec','rcd-lab','chown','-R','1000:1000','/work/'+str(out.relative_to(ROOT))],check=True)
                print(rep,mode,run.returncode,run.stdout.strip(),flush=True)
                if run.returncode:raise SystemExit(run.returncode)
        screen()
    else:
        if not screen():raise RuntimeError('Quiet screen failed; retain trial and do not run full')
        for rep in range(1,4):
            for mode in (['control','quiet'] if rep%2 else ['quiet','control']):
                run=run_one('blocking_ack',rep,125,TRIAL/'full'/mode,golden_image=EXP2_GOLDEN,
                    direct_boot_dir=quiet if mode=='quiet' else None)
                if not (run/'meta.json').exists():raise RuntimeError(f'Incomplete: {run}')
    subprocess.run(['docker','compose','stop','lab','controller','ids'],check=True)


if __name__=='__main__':main()
