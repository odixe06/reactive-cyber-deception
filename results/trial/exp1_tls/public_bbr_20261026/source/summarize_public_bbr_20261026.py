"""Matched and repeat-control metrics; never invent a successful backend handover."""
import json
from pathlib import Path
from rcd.netexp.analyze_exp1_tls import analyse, compare, redirection, window
ROOT=Path('results/trial/exp1_tls/public_bbr_20261026')
rows=[]
for method in ['cubic','public_bbr']:
    base=ROOT/method; run=base/'redirect/h2_r1'; ctrl=base/'control/h2_r1'; repeat=base/'control/h2_r2'
    row={'method':method,'redirect':analyse(run,ctrl)}
    offset=redirection(run,'h2')
    if offset is not None:
        row['repeat_control']=compare(window(repeat,'h2',offset,20),window(ctrl,'h2',offset,20))
    for phase,folder in [('control1',ctrl),('redirect',run),('control2',repeat)]:
        row[phase+'_congestion']=json.loads((folder/'congestion_control.json').read_text())
    rows.append(row)
(ROOT/'comparison.json').write_text(json.dumps({'note':'N=1 redirect/method scout, control-repeat same offset; primary KS unchanged. Null comparison if handover absent; no promotion based on isolated p-values.','methods':rows},indent=2))
for row in rows: print(json.dumps(row,indent=2))
