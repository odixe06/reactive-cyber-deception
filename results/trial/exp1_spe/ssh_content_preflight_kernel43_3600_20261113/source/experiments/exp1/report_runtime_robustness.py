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


def continuation_inputs(parent):
    """Retain whole finalized pairs only; never match a singleton across boots."""
    protocol=json.loads((parent/'protocol.json').read_text())
    report=json.loads((parent/'readiness.json').read_text())
    assert protocol['design'].get('thermal_state_record_only'),'Diagnostic continuation only'
    assert 'continuation' not in protocol,'Nested continuation requires a separate audit'
    for name,digest in protocol['source_hashes'].items():
        assert hashlib.sha256((parent/'source'/name).read_bytes()).hexdigest()==digest
    finalized={}
    for attempt in report['attempts']:
        if not attempt.get('completed'):continue
        run=parent/attempt['run']
        outcome=json.loads((run/'outcome.json').read_text())
        assert outcome['completed'] and (run/'integrity_run.json').exists(),'Incomplete finalized raw'
        assert attempt.get('checks') and all(v for k,v in attempt['checks'].items() if k!='thermal_bound'), 'Parent quality failure'
        key=(attempt['case'],attempt['rep'],attempt['condition'])
        assert key not in finalized,'Duplicate parent observation'
        finalized[key]=attempt
    pairs={(case,rep) for case,rep,_ in finalized
           if all((case,rep,c) in finalized for c in protocol['design']['conditions'])}
    retained=[a for a in report['attempts'] if (a['case'],a['rep']) in pairs]
    return protocol,retained,pairs


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,required=True)
    args=ap.parse_args();root=args.root
    protocol=json.loads((root/'protocol.json').read_text());report=json.loads((root/'readiness.json').read_text());design=protocol['design']
    for name,digest in protocol['source_hashes'].items():
        assert hashlib.sha256((root/'source'/name).read_bytes()).hexdigest()==digest
    attempts=report['attempts'];planned=report['planned'];retained_count=0
    if 'continuation' in protocol:
        provenance=protocol['continuation'];parent=Path(provenance['parent_root'])
        for name,digest in provenance['parent_file_hashes'].items():
            assert hashlib.sha256((parent/name).read_bytes()).hexdigest()==digest,'Parent checkpoint changed'
        old,retained,pairs=continuation_inputs(parent)
        assert old['design']==design and old['expected_policy']==protocol['expected_policy'] and old['images']==protocol['images']
        assert sorted([list(key) for key in pairs])==provenance['retained_pairs']
        retained_count=len(retained);attempts=retained+attempts;planned=len(old['queue'])
    complete=report['status']=='all_planned_attempts_recorded' and len(report['attempts'])==report['planned']
    expected_keys={(case,rep,c) for case in design['cases'] for rep in range(1,design['repetitions_per_case_condition']+1) for c in design['conditions']}
    actual_keys=[(a['case'],a['rep'],a['condition']) for a in attempts]
    complete=complete and len(actual_keys)==len(expected_keys) and set(actual_keys)==expected_keys
    operational=complete and all(a.get('completed') and a.get('checks') and all(a['checks'].values()) for a in attempts)
    diagnostic=design.get('thermal_state_record_only',False)
    record_only=design.get('record_only_checks',['thermal_bound'] if diagnostic else [])
    diagnostic_eligible=complete and all(a.get('completed') and a.get('checks') and
        all(a['checks'].get(k) is True for k in design.get('required_runtime_checks',[])) and
        all(v for k,v in a['checks'].items() if k not in record_only) for a in attempts)
    result={'ceiling_mhz':protocol['ceiling_mhz'],'planned':planned,'attempted':len(attempts),
            'complete':complete,'operational_pass':operational,'paired':[],'qualified':False,
            'official_imported_samples':0,'limitations':f"Finite N{design['repetitions_per_case_condition']} paired bootstrap within declared CPU/RAM proxy;not immunity to arbitrary processes or a globally optimal frequency. Profiles measured sequentially."}
    if operational or (diagnostic and diagnostic_eligible):
        by_key={(a['case'],a['rep'],a['condition']):a for a in attempts}
        timing_pass=True;worst=0
        for case in design['cases']:
            for field,group in [('rtt_mean_clients','metrics'),('rtt_p99_worst_client','metrics'),
                                ('completed_requests_per_s','operational')]:
                values={condition:[by_key[(case,rep,condition)][group][field]
                                   for rep in range(1,design['repetitions_per_case_condition']+1)]
                        for condition in design['conditions']}
                interval=paired_interval(values['challenge'],values['background'],design['bootstrap_repetitions'],design['seed'])
                lower,upper=interval['ci95']
                bound=design.get('maximum_paired_timing_change_fraction_by_metric',{}).get(
                    field,design['maximum_paired_timing_change_fraction'])
                passed=lower>=1-bound and upper<=1+bound;timing_pass &= passed
                worst=max(worst,abs(lower-1),abs(upper-1))
                result['paired'].append({'case':case,'metric':field,**interval,'tolerance_fraction':bound,
                    'tolerance_pass':bool(passed),'reference_1pct_pass':bool(lower>=.99 and upper<=1.01)})
        result.update(qualified=bool(timing_pass) and not diagnostic,worst_ci_deviation_fraction=worst)
        if diagnostic:result['diagnostic_timing_within_tolerance']=bool(timing_pass)
    if diagnostic:result['diagnostic_only']=True
    if 'record_only_checks' in design:result['record_only_checks']=record_only
    if retained_count:
        result.update(retained_observations=retained_count,new_phase_planned=report['planned'],
                      new_phase_attempted=len(report['attempts']),cross_boot_pairs_allowed=False,
                      limitations=result['limitations']+' Complete pairs retained across two boots; no pair crosses reboot. Boot-level effects remain a limitation.')
    (root/'sensitivity.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result),flush=True)


if __name__=='__main__':
    main()
