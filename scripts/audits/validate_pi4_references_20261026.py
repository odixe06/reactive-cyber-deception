"""Reject a reference benchmark whose actual worker count differs from the host recipe."""
import json
import re
from pathlib import Path

ROOT=Path('results/trial/exp4/pi4_indirect_calibration_20261026')

def audit(root=ROOT):
    rows=[]
    for label in ['1500','1800']:
        source=root/f'reference/pi4_{label}.txt';text=source.read_text()
        first=text.split('\n24:',1)[0]
        matches=re.findall(r'# Benchmark threads:\s*(\d+)',first)
        workers=int(matches[-1]) if matches else None
        rows.append({'reference_mhz':label,'first_benchmark_threads':workers,'expected_host_benchmark_threads':1,
                     'matches_host_worker_count':workers==1,
                     'note':'Taskset or100%CPU usage does not prove one benchmark worker.'})
    return {'valid':all(r['matches_host_worker_count'] for r in rows),'references':rows,
            'decision':'Reject frequency comparison if any actual worker count differs; prior aggregate score matching is insufficient.'}

if __name__=='__main__':
    result=audit();(ROOT/'reference_validation.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2));raise SystemExit(0 if result['valid'] else 1)
