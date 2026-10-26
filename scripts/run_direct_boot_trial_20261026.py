"""Five alternating cold boot-only pairs: same image, BIOS/GRUB versus direct Linux boot."""
import subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
trial=ROOT/'results/trial/exp2/direct_kernel_20261026'
for rep in range(1,6):
    modes=['control','treatment'] if rep%2 else ['treatment','control']
    for mode in modes:
        out=trial/f'boot_only/{mode}/r{rep}'
        if (out/'boot_r1.json').exists():continue
        out.mkdir(parents=True,exist_ok=True)
        cmd=['docker','exec','-e','RCD_GOLDEN_IMAGE=/work/lab/images/victim-no-honeydata.qcow2']
        if mode=='treatment':cmd+=['-e','RCD_VM_DIRECT_BOOT=/work/lab/images/exp2-direct-boot']
        cmd+=['rcd-lab','python3','/work/lab/exp2_boot_bench.py','--reps','1','--out','/work/'+str(out.relative_to(ROOT))]
        r=subprocess.run(cmd,capture_output=True,text=True,timeout=240)
        (out/'command.log').write_text(r.stdout+r.stderr)
        subprocess.run(['docker','exec','rcd-lab','chown','-R','1000:1000','/work/'+str(out.relative_to(ROOT))],check=True)
        print(rep,mode,r.returncode,r.stdout.strip(),flush=True)
        if r.returncode:raise SystemExit(r.returncode)
