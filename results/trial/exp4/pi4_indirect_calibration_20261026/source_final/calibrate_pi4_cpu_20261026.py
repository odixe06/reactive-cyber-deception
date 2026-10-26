"""Indirect controller CPU calibration against public Pi4 7zip16.02 dict24 single-thread ratings.
Not Pi hardware emulation. No paper outcome is used to choose quota.
"""
import hashlib
import json
import re
import statistics
from scripts.validate_pi4_references_20261026 import audit
import subprocess
from pathlib import Path
ROOT=Path('results/trial/exp4/pi4_indirect_calibration_20261026')

def rating(text):
    line=next(line for line in text.splitlines() if line.startswith('24:'))
    left,right=line.split('|')
    c=float(left.split()[-1]); d=float(right.split()[-1])
    return {'compress':c,'decompress':d,'mean':(c+d)/2}

if not audit(ROOT)['valid']:
    raise SystemExit('Reference worker count differs; calibration rejected before benchmarking.')

base=rating((ROOT/'calibration_base.log').read_text())
assert '16.02' in (ROOT/'calibration_base.log').read_text()
results={}
for mhz in [1500,1800]:
    source=ROOT/f'reference/pi4_{mhz}.txt'; target=rating(source.read_text())
    quota=round(10000*target['mean']/base['mean']/100)*100
    attempts=[]
    for attempt in range(1,3):
        scores=[]
        for rep in range(1,4):
            log=ROOT/f'calibration_{mhz}_a{attempt}_r{rep}.log'
            if not log.exists():
                output=subprocess.check_output(['docker','run','--rm','--cpuset-cpus=8',
                    '--cpu-period=10000',f'--cpu-quota={quota}','--memory=4g','--memory-swap=4g',
                    'rcd/pi4-calibrator:20261026','b','1','-md24','-mmt1'],text=True)
                log.write_text(output)
            scores.append(rating(log.read_text()))
            print(mhz,attempt,rep,quota,scores[-1],flush=True)
        median={key:statistics.median(s[key] for s in scores) for key in target}
        error={key:median[key]/target[key]-1 for key in target}
        attempts.append({'quota_us':quota,'scores':scores,'median':median,'relative_error':error})
        if abs(error['mean'])<=.05:break
        quota=round(quota*target['mean']/median['mean']/100)*100
    result={'reference_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
            'reference_target':target,'attempts':attempts,'quota_us':attempts[-1]['quota_us'],
            'aggregate_within_5pct':abs(attempts[-1]['relative_error']['mean'])<=.05,
            'components_within_5pct':all(abs(attempts[-1]['relative_error'][k])<=.05 for k in ['compress','decompress'])}
    results[str(mhz)]=result
    (ROOT/'calibration.json').write_text(json.dumps({'method':'Only common dict24 row of first single-thread result; arithmetic mean of wall Rating (not R/U); raw Pi1GB armhf different from paper4GB. One internal iteration per host measurement,3 outer replicates; max2 adjustments,5%aggregate gate. Compression/decompression errors retained; not Ryu or wholePi calibration.','base':base,'profiles':results},indent=2))
    if not result['aggregate_within_5pct']:raise RuntimeError(f'Aggregate calibration not stable: {mhz}')
