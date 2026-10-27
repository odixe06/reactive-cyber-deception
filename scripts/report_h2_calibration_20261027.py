"""Compact, reproducible report of all fresh KS definitions and measured rates."""
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

import numpy as np

from scripts.run_h2_calibration_20261027 import OUT, ARMS


def main():
    comparison=json.loads((OUT/'comparison.json').read_text())['rows']
    tests=list(csv.DictReader((OUT/'ks_tests.csv').open()))
    groups=list(csv.DictReader((OUT/'ks_groups.csv').open()))
    permutations=json.loads((OUT/'permutation.json').read_text())['rows']
    report={'numerics':{'tests':len(tests),'maximum_D_error':max(abs(float(r['D'])-float(r['D_ecdf'])) for r in tests),
        'exact_fallbacks_by_n':dict(Counter(r['n'] for r in tests if r['actual_method']=='asymp')),
        'exact_asymp_verdict_flips':sum((float(r['p_exact_requested'])>.1)!=(float(r['p_asymp'])>.1) for r in tests)},
        'rates':{},'groups':groups,'permutation':{},'note':'Every sample definition is diagnostic except original primary; no automatic promotion.'}
    all_rounds=[]
    for arm in ARMS:
        rows=[r for r in comparison if r['arm']==arm]
        report['rates'][arm]={}
        for field in ['th_pre_mbps','th_post_mbps','d_th_pct','d_rtt_ms']:
            a=np.array([r['primary'][field] for r in rows])
            report['rates'][arm][field]={'mean':float(a.mean()),'sd':float(a.std(ddof=1))}
        for r in rows:
            rep=r['rep'];primary=r['primary'];repeat=r['repeat_control']
            for phase in ['control','redirect','repeat']:
                number=rep if phase=='redirect' else 2*rep-1 if phase=='control' else 2*rep
                run=OUT/arm/('redirect' if phase=='redirect' else 'control')/f'h2_r{number}'
                all_rounds.append({'arm':arm,'rep':rep,'phase':phase,'rate_mbps':ARMS[arm],
                    'rtt_ms':primary['rtt_pre_ms'] if phase=='control' else primary['rtt_post_ms'] if phase=='redirect' else repeat['rtt_test'],
                    'th_mbps':primary['th_pre_mbps'] if phase=='control' else primary['th_post_mbps'] if phase=='redirect' else repeat['th_test'],
                    'pair_p_min':None if phase=='control' else primary['ks_p_min'] if phase=='redirect' else repeat['ks_p_min'],
                    'client_exit':json.loads((run/'meta.json').read_text())['client_exit']})
    for block in [1,25,100]:
        report['permutation'][str(block)]={'windows':len(permutations),
            'failed':sum(next(v for v in r['permutations'] if v['block']==block)['p']<=.1 for r in permutations),
            'verdict_flips':sum((r['p_exact_requested']>.1)!=(next(v for v in r['permutations'] if v['block']==block)['p']>.1) for r in permutations)}
    with (OUT/'all_rounds.csv').open('w',newline='') as fh:
        w=csv.DictWriter(fh,fieldnames=list(all_rounds[0]));w.writeheader();w.writerows(all_rounds)
    (OUT/'overview.json').write_text(json.dumps(report,indent=2)+'\n')
    frozen=json.loads((OUT/'source_manifest.json').read_text())
    for name,digest in frozen['sha256'].items():
        snapshot=OUT/'source'/Path(name).name
        if snapshot.name=='audit_fresh_h2_ks_20261027.py':snapshot=snapshot.with_name('audit_fresh_h2_ks_preregistered.py')
        assert hashlib.sha256(snapshot.read_bytes()).hexdigest()==digest,('Frozen snapshot mismatch',snapshot)
    (OUT/'cohort_integrity.json').write_text(json.dumps({'frozen_source_snapshots_verified':len(frozen['sha256']),
        'network_completed_runs':18,'analysis_revision':'Only numerical method warning logging; declared original source preserved.',
        'later_source_change':'Optional nginx request-cap setting added after measurement in a separate trial; original lab source snapshot unchanged.'},indent=2)+'\n')
    hashes={}
    for p in OUT.rglob('*'):
        if p.is_file() and 'source' not in p.parts and p.name not in ['README.md','raw_manifest.json']:
            with p.open('rb') as fh:hashes[str(p.relative_to(OUT))]=hashlib.file_digest(fh,'sha256').hexdigest()
    (OUT/'raw_manifest.json').write_text(json.dumps(hashes,indent=2)+'\n')
    source=Path(__file__);(OUT/'source'/source.name).write_bytes(source.read_bytes())
    print(json.dumps({'numerics':report['numerics'],'rates':report['rates'],'permutation':report['permutation']},indent=2))


if __name__=='__main__':main()
