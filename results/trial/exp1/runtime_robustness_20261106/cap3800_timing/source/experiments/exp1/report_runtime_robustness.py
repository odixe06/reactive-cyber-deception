"""Predeclared paired sensitivity analysis; no outcome-based sample filtering."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np


def paired_interval(challenge,background,repetitions=10000,seed=20261106):
    challenge,background=np.asarray(challenge,float),np.asarray(background,float)
    assert challenge.shape==background.shape and len(challenge)>=2
    assert np.all(challenge>0) and np.all(background>0)
    differences=np.log(challenge/background)
    rng=np.random.default_rng(seed)
    boot=np.exp(rng.choice(differences,size=(repetitions,len(differences))).mean(axis=1))
    lo,hi=np.quantile(boot,[.025,.975])
    return {'ratio':float(np.exp(differences.mean())),'ci95':[float(lo),float(hi)]}


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,required=True)
    args=ap.parse_args();root=args.root
    protocol=json.loads((root/'protocol.json').read_text());report=json.loads((root/'readiness.json').read_text());design=protocol['design']
    for name,digest in protocol['source_hashes'].items():
        assert hashlib.sha256((root/'source'/name).read_bytes()).hexdigest()==digest
    complete=report['status']=='all_planned_attempts_recorded' and len(report['attempts'])==report['planned']
    operational=complete and all(a.get('completed') and a.get('checks') and all(a['checks'].values()) for a in report['attempts'])
    diagnostic=design.get('thermal_state_record_only',False)
    diagnostic_eligible=complete and all(a.get('completed') and a.get('checks') and
        all(v for k,v in a['checks'].items() if k!='thermal_bound') for a in report['attempts'])
    result={'ceiling_mhz':protocol['ceiling_mhz'],'planned':report['planned'],'attempted':len(report['attempts']),
            'complete':complete,'operational_pass':operational,'paired':[],'qualified':False,
            'official_imported_samples':0,'limitations':'Finite N6 paired bootstrap screen within declared CPU/RAM proxy;not immunity to arbitrary processes or a globally optimal frequency. Profiles measured sequentially.'}
    if operational or (diagnostic and diagnostic_eligible):
        by_key={(a['case'],a['rep'],a['condition']):a for a in report['attempts']}
        timing_pass=True;worst=0
        for case in design['cases']:
            for field,group in [('rtt_mean_clients','metrics'),('rtt_p99_worst_client','metrics'),
                                ('completed_requests_per_s','operational')]:
                values={condition:[by_key[(case,rep,condition)][group][field]
                                   for rep in range(1,design['repetitions_per_case_condition']+1)]
                        for condition in design['conditions']}
                interval=paired_interval(values['challenge'],values['background'],design['bootstrap_repetitions'],design['seed'])
                lower,upper=interval['ci95'];bound=design['maximum_paired_timing_change_fraction']
                passed=lower>=1-bound and upper<=1+bound;timing_pass &= passed
                worst=max(worst,abs(lower-1),abs(upper-1))
                result['paired'].append({'case':case,'metric':field,**interval,'tolerance_pass':bool(passed)})
        result.update(qualified=bool(timing_pass) and not diagnostic,worst_ci_deviation_fraction=worst)
        if diagnostic:result['diagnostic_timing_within_tolerance']=bool(timing_pass)
    if diagnostic:result['diagnostic_only']=True
    (root/'sensitivity.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result),flush=True)


if __name__=='__main__':
    main()
