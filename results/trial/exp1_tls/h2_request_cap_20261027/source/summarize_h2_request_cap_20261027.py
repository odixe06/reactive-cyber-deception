"""Keep request-limit controls separate from full redirection evidence."""
import csv
import hashlib
import json
import re
import shutil
from pathlib import Path

from rcd.netexp.analyze_exp1_tls import read_flow
from scripts.run_h2_request_cap_20261027 import OUT


def main():
    rows=[]
    for cap in [1000,100000]:
        for rep in [1,2]:
            run=OUT/str(cap)/f'h2_r{rep}'
            meta=json.loads((run/'meta.json').read_text())
            flow=read_flow(run/'a1.pcap',8443)
            rst=flow[(flow['flags']&4)>0]
            counts=re.search(r'requests: (\d+) total, (\d+) started, (\d+) done, (\d+) succeeded, (\d+) failed, (\d+) errored, (\d+) timeout',(run/'client.log').read_text())
            assert counts,run
            requests=dict(zip(['total','started','done','succeeded','failed','errored','timeout'],map(int,counts.groups())))
            events=list(csv.DictReader((run/'controller/events.csv').open()))
            assert not any(r['event']=='handover_done' for r in events),'Control unexpectedly redirected'
            rows.append({'request_cap':cap,'rep':rep,'client_exit':meta['client_exit'],
                **{f'requests_{k}':v for k,v in requests.items()},'rst_packets':len(rst),
                'first_rst_s':float(rst.t.min()-flow.t.min()) if len(rst) else None,
                'flow_duration_s':float(flow.t.max()-flow.t.min()),'selected_client_port':int(flow.cport.iloc[0]),
                'client_SYN_count_selected_flow':int((flow.c2s&((flow['flags']&2)>0)).sum()),
                'redirected':False,'rate_mbps':meta['h2_fq_mbps']})
    with (OUT/'rounds.csv').open('w',newline='') as fh:
        writer=csv.DictWriter(fh,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    (OUT/'comparison.json').write_text(json.dumps({'rows':rows,'scope':'Two pairs of control-only mechanism checks; not redirection/KS acceptance evidence.'},indent=2)+'\n')
    hashes={}
    for p in OUT.rglob('*'):
        if p.is_file() and p.name not in ['README.md','comparison.json','rounds.csv','raw_manifest.json'] and 'source' not in p.parts:
            with p.open('rb') as fh:hashes[str(p.relative_to(OUT))]=hashlib.file_digest(fh,'sha256').hexdigest()
    (OUT/'raw_manifest.json').write_text(json.dumps(hashes,indent=2)+'\n')
    shutil.copyfile(__file__,OUT/'source'/Path(__file__).name)
    for r in rows:print(r,flush=True)


if __name__=='__main__':main()
