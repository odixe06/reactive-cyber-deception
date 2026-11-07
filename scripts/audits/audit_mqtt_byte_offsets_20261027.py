"""PUBLISH completion timing from TCP byte ranges; preserve split/coalesced cases."""
import csv
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
from scipy.stats import ks_2samp

from rcd.netexp.analyze_exp1_tls import read_flow, redirection
from scripts.audits.audit_mqtt_intervals_20261027 import ARMS, BASE, components, describe, validate_stream

OUT = BASE/'mqtt_byte_offsets_20261027'


def completion_indices(sequences, lengths, boundaries):
    """Map exclusive byte-end offsets to containing packets, including TCP wrap."""
    validate_stream(sequences, lengths)
    assert len(lengths) and all(int(n)>0 for n in lengths), 'Empty/non-payload stream'
    boundaries = np.asarray(boundaries, dtype=np.int64)
    assert np.all(boundaries>0) and np.all(np.diff(boundaries)>0), 'Invalid write boundaries'
    ends = np.cumsum(lengths, dtype=np.int64)
    return np.searchsorted(ends, boundaries, side='left'), boundaries<=ends[-1]


def mapped_trace(run):
    with (run/'publish_timing.csv').open() as fh: rows = list(csv.DictReader(fh))
    starts = sorted((r for r in rows if r['event']=='publish_start'), key=lambda r:int(r['index']))
    returns = {int(r['index']):r for r in rows if r['event']=='publish_return'}
    done = {int(r['mid']):r for r in rows if r['event']=='publish_done'}
    writes = sorted((r for r in rows if r['event']=='socket_write'), key=lambda r:int(r['start_ns']))
    assert len(starts)==len(returns)==len(done)==8700, 'Incomplete publish trace'
    assert [int(r['index']) for r in starts]==list(range(8700)), 'Missing publish index'
    assert all(int(r['size'])==int(r['sent'])>0 for r in writes), 'Partial/unknown write'
    assert all(int(a['t_ns'])<=int(b['start_ns']) for a,b in zip(writes,writes[1:])), 'Overlapping writes'
    assert writes[0]['packet_type']=='1' and int(writes[0]['sent'])==28, 'Missing CONNECT anchor'
    pubs = [r for r in writes if r['packet_type']=='3']
    assert len(pubs)==8700 and all(int(r['sent'])==1026 for r in pubs), 'Unexpected PUBLISH writes'
    for i,(p,w) in enumerate(zip(starts,pubs)):
        ret = returns[i]
        assert int(ret['rc'])==0 and int(ret['mid']) in done, 'Publish not completed'
        assert int(p['t_ns'])<=int(w['start_ns'])<=int(w['t_ns'])<=int(done[int(ret['mid'])]['t_ns']), 'Ambiguous publish/write association'
        assert i==8699 or int(w['t_ns'])<int(starts[i+1]['t_ns']), 'Write overlaps next publish'
    all_ends = np.cumsum([int(r['sent']) for r in writes], dtype=np.int64)
    boundaries = all_ends[[i for i,r in enumerate(writes) if r['packet_type']=='3']]
    packet_sets = {}; info = {}; anchor = None
    for tap in ['a1','front']:
        flow = read_flow(run/(tap+'.pcap'),1883)
        assert not ((flow['flags']&4)>0).any(), 'TCP reset'
        data = flow[flow.c2s & (flow.len>0)]
        syn = flow[flow.c2s & ((flow['flags']&2)>0)]
        assert len(syn)==1 and int(data.seq.iloc[0])==(int(syn.seq.iloc[0])+1)%2**32, 'Missing SYN/byte-zero anchor'
        if anchor is None: anchor = int(data.seq.iloc[0])
        assert int(data.seq.iloc[0])==anchor, 'Different public TCP sequence'
        assert int(data.len.sum())<=int(all_ends[-1]), 'Untraced stream bytes'
        indices,covered = completion_indices(data.seq.tolist(),data.len.tolist(),boundaries)
        ticks = data.t_ticks.to_numpy(np.int64)
        assert np.all(np.diff(ticks)>=0), 'Capture timestamp inversion'
        count = int(covered.sum())
        assert count and np.all(covered[:count]), 'Not a captured byte prefix'
        ns = ticks*(10**9//flow.attrs['timestamp_resolution'])
        selected = indices[:count]
        first_packets = np.searchsorted(np.cumsum(data.len.to_numpy(np.int64)), boundaries[:count]-1025, side='left')
        packet_sets[tap] = {'ns':ns[selected], 'epoch':data.t.to_numpy()[selected], 'indices':selected}
        info[tap] = {'captured_publishes':count, 'full_publish_coverage':count==8700,
            'captured_bytes':int(data.len.sum()), 'traced_bytes':int(all_ends[-1]),
            'coalesced_completion_intervals':int(np.sum(np.diff(selected)==0)),
            'split_messages':int(np.sum(first_packets!=selected)),
            'timestamp_resolution':flow.attrs['timestamp_resolution'], 'flow_start':float(flow.t.min())}
    count = min(len(v['ns']) for v in packet_sets.values())
    values = components([int(r['deadline_ns']) for r in starts[:count]],
        [int(r['t_ns']) for r in starts[:count]], [int(r['t_ns']) for r in pubs[:count]],
        packet_sets['a1']['ns'][:count],packet_sets['front']['ns'][:count])
    return values,packet_sets,info,count


def main():
    OUT.mkdir(parents=True,exist_ok=True); rows=[]; tests=[]; hashes={}
    for arm in ARMS:
        for rep in [1,2,3]:
            root=BASE/(arm+'_20261027')
            paths={'redirect':root/f'redirect/mqtt_r{rep}', 'control':root/f'control/mqtt_r{2*rep-1}',
                   'repeat':root/f'control/mqtt_r{2*rep}'}
            offset=redirection(paths['redirect'],'mqtt'); assert offset is not None
            group={}; entry={'arm':arm,'rep':rep,'runs':{}}
            for phase,run in paths.items():
                try:
                    values,packets,coverage,count=mapped_trace(run)
                    lo=coverage['a1']['flow_start']+offset
                    assert all(p['epoch'][0]<=lo and p['epoch'][-1]>=lo+20 for p in packets.values()), 'Incomplete 20s capture coverage'
                    epoch=packets['a1']['epoch'][:count]
                    select=(epoch[:-1]>=lo)&(epoch[1:]<=lo+20)
                    assert select.sum()>=500, 'Insufficient matched intervals'
                    selected={k:v[select] for k,v in values.items()};group[phase]=selected
                    error=(selected['front_interval']-selected['deadline_interval'])/1000
                    covariance={k:float(np.cov(v/1000,error,ddof=1)[0,1]) for k,v in selected.items() if k.endswith('_delta')}
                    assert np.isclose(sum(covariance.values()),np.var(error,ddof=1)), 'Variance closure failed'
                    entry['runs'][phase]={'eligible':True,'run':str(run),'coverage':coverage,
                        'matched_publishes':count,'window_intervals':int(select.sum()),
                        'statistics':{k:describe(v) for k,v in selected.items()},
                        'variance_covariance_contributions_us2':covariance,
                        'total_front_error_variance_us2':float(np.var(error,ddof=1))}
                except AssertionError as exc:
                    entry['runs'][phase]={'eligible':False,'run':str(run),'reason':str(exc)}
                for p in [run/'publish_timing.csv',run/'a1.pcap',run/'front.pcap']:
                    with p.open('rb') as fh:hashes[str(p)]=hashlib.file_digest(fh,'sha256').hexdigest()
            for a,b,label in [('redirect','control','primary_pair'),('repeat','control','repeat_pair')]:
                if a not in group or b not in group: continue
                for component in ['publish_interval','write_interval','a1_interval','front_interval']:
                    x,y=group[a][component],group[b][component]
                    for start in range(0,min(len(x),len(y))-499,500):
                        result=ks_2samp(x[start:start+500],y[start:start+500],method='auto',alternative='two-sided')
                        tests.append({'arm':arm,'rep':rep,'pair':label,'component':component,'window':start//500,
                            'D':float(result.statistic),'p':float(result.pvalue)})
            rows.append(entry);print(arm,rep,{k:v['eligible'] for k,v in entry['runs'].items()},flush=True)
    (OUT/'comparison.json').write_text(json.dumps({'rows':rows,'note':'Diagnostic completion intervals, not raw packet IPI; no primary change. Cross-clock intervals include rate drift/quantization; covariance is not causal attribution.'},indent=2)+'\n')
    if tests:
        with (OUT/'window_tests.csv').open('w',newline='') as fh:
            writer=csv.DictWriter(fh,fieldnames=list(tests[0]));writer.writeheader();writer.writerows(tests)
    (OUT/'input_manifest.json').write_text(json.dumps(hashes,indent=2)+'\n')
    source=OUT/'source';source.mkdir(exist_ok=True)
    for p in [Path(__file__),Path('scripts/audits/audit_mqtt_intervals_20261027.py')]:shutil.copyfile(p,source/p.name)


if __name__=='__main__':main()
