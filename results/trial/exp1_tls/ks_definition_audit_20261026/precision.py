"""Compare epoch-float IPI and native microsecond tick IPI; keep identical packets/windows."""
from pathlib import Path
import json
import struct
import sys

import numpy as np
import pandas as pd
from scipy.stats import ks_2samp

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from rcd.netexp import analyze_exp1_tls as A

out = Path(__file__).resolve().parent
rows, audit = [], []
for name, stamp in [('dataplane_proxy16', '20261025'), ('fq_source_only', '20261026'), ('cake_source_only', '20261026')]:
    base = ROOT / f'results/trial/exp1_tls/{name}_{stamp}'
    run = base / 'redirect/h2_r1'
    df = A.read_flow(run / 'a1.pcap', 8443)
    ev = pd.read_csv(run / 'controller/events.csv')
    r = float(ev[ev.event == 'handover_done'].t.iloc[0]) - df.t.min()
    arrays = {}
    for role in ['redirect', 'control']:
        pcap = base / f'{role}/h2_r1/a1.pcap'
        with pcap.open('rb') as fh:
            magic = fh.read(24)[:4]
            assert magic in [b'\xd4\xc3\xb2\xa1', b'\xa1\xb2\xc3\xd4'], 'requires native microsecond PCAP'
            endian = '<' if magic == b'\xd4\xc3\xb2\xa1' else '>'
            checked = 0
            for _ in range(1000):
                header = fh.read(16)
                if len(header) != 16:break
                sec, micro, size, original = struct.unpack(endian + 'IIII', header)
                assert round((sec + micro / 1e6) * 1e6) == sec * 1000000 + micro
                fh.seek(size, 1);checked += 1
        d = df if role == 'redirect' else A.read_flow(pcap, 8443)
        t = d[(~d.c2s) & (d.t >= d.t.min()+r) & (d.t <= d.t.min()+r+20)].t.to_numpy(float)
        floats = np.diff(t)
        ticks = np.diff(np.rint(t*1e6).astype(np.int64))
        arrays[role] = floats, ticks
        audit.append(dict(case=name, role=role, raw_headers_checked=checked,
                          native_precision='microsecond', tick_recovery_matches_raw_headers=True,
                          max_float_error_us=float(np.max(abs(floats*1e6-ticks))),
                          negative_intervals=int((ticks<0).sum())))
    n = min(len(arrays['redirect'][0]), len(arrays['control'][0])) // 500
    for i in range(n):
        a, b = slice(i*500,(i+1)*500), slice(i*500,(i+1)*500)
        f = ks_2samp(arrays['redirect'][0][a], arrays['control'][0][b])
        t = ks_2samp(arrays['redirect'][1][a], arrays['control'][1][b])
        rows.append(dict(case=name,window=i,D_float=f.statistic,p_float=f.pvalue,
                         D_ticks=t.statistic,p_ticks=t.pvalue,pass_changed=(f.pvalue>.1)!=(t.pvalue>.1)))
pd.DataFrame(rows).to_csv(out/'precision_windows.csv',index=False)
(out/'precision_audit.json').write_text(json.dumps(audit,indent=2))
d=pd.DataFrame(rows)
print(d.groupby('case')[['p_float','p_ticks']].min().to_string())
print('classification changes',int(d.pass_changed.sum()),'of',len(d))
