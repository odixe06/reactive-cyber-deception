"""Final offline supplement: A control null, paired CI checks, boot strata."""
import sys,json,itertools
from pathlib import Path
import numpy as np
from scipy import stats
sys.path.insert(0,str(Path.cwd()))
from experiments.exp1_spe import a_isolation_analysis as a
from experiments.exp1_spe.full_analysis import complete_runs, summarize
base=Path('results/official/exp1_spe')
roots=[base/n for n in ('full_ablation_kernel43_3600_20261114','full_ablation_resume4_kernel43_3600_20261114','full_ablation_resume10_kernel43_3600_20261114')]
out=roots[-1]/'analysis'
d=json.loads((out/'analysis.json').read_text());runs=complete_runs(roots)
results={tuple([int(k.split('/')[0])]+k.split('/')[1:]):v for k,v in d['pairs'].items()}
strata={}
for label,lo,hi in [('boot1',1,3),('boot2',4,9),('boot3',10,20)]:
 summary,ablation=summarize({k:v for k,v in results.items() if lo<=k[0]<=hi})
 strata[label]={'blocks':[lo,hi],'summary':summary,'ablation_paired':ablation}
(out/'by_boot.json').write_text(json.dumps(strata,indent=1))
checks=0
for contrast,entry in d['ablation_paired'].items():
 workload,contrast=contrast.split('/');other=contrast.removeprefix('full-')
 pairs=[(v,results[(b,w,other)]) for (b,w,br),v in results.items() if w==workload and br=='full']
 for metric,s in entry.items():
  def value(v):
   return v.get('gap',{}).get('delta_ms') if metric=='gap_delta_ms' else (None if v.get('d_rtt_ms') is None else abs(v['d_rtt_ms'])) if metric=='abs_d_rtt_ms' else v.get(metric)
  xs=[value(x)-value(y) for x,y in pairs if value(x) is not None and value(y) is not None]
  assert len(xs)==s['n'];assert np.isclose(np.mean(xs),s['mean']);assert np.isclose(np.std(xs,ddof=1),s['sd'])
  half=stats.t.ppf(.975,len(xs)-1)*np.std(xs,ddof=1)/np.sqrt(len(xs))
  assert np.allclose([np.mean(xs)-half,np.mean(xs)+half],s['ci95']);checks+=1
null={}
for branch in ('full','noO','noD','noA'):
 controls={b:pair[1] for (b,w,br),pair in runs.items() if w=='a_suite' and br==branch}
 samples={}
 for block,run in sorted(controls.items()):
  cut=a.application(run)['cut'];roles={}
  for role,port in a.PROTOCOL['roles'].items():
   ip=a.PROTOCOL['identity']['attacker' if role.startswith('attacker') else 'legit']
   frame=a.public_flow(run/('a1.pcap' if role.startswith('attacker') else 'l1.pcap'),ip,port)[0]
   roles[role]=a.window_stats(frame,cut) if cut is not None and not frame.empty else None
  samples[block]=roles
 pairs=[]
 for i,j in itertools.combinations(sorted(samples),2):
  roles={}
  for role in a.PROTOCOL['roles']:
   x,y=samples[i][role],samples[j][role]
   roles[role]=None if x is None or y is None else {'d_rtt_ms':x['rtt_ms']-y['rtt_ms'],'d_th_pct':100*(x['th_mbps']/y['th_mbps']-1) if y['th_mbps'] else None}
  pairs.append({'blocks':[i,j],'roles':roles})
 null[branch]={'control_samples':samples,'pairwise_null':pairs,'orientation':'earlier block minus later; 10 dependent pairs, not independent N10; controls with functional failures retained'}
 print('A_NULL',branch,flush=True)
(out/'a_control_null.json').write_text(json.dumps(null,indent=1))
(out/'paired_numeric_audit.json').write_text(json.dumps({'status':'PASS','paired_CI_checks':checks},indent=1))
print('SUPPLEMENT_COMPLETE',flush=True)
