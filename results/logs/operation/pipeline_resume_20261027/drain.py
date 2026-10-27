import json,os,subprocess,time
from pathlib import Path
root=Path('/home/odixe/project/reactive-cyber-deception');os.chdir(root)
out=root/'results/logs/operation/pipeline_resume_20261027'
state=out/'drain_state.json'
py='/home/odixe/Tools/miniconda3/envs/rcd/bin/python'
env={**os.environ,'PYTHONPATH':'.'}
def record(phase,**extra):
 state.write_text(json.dumps({'pid':os.getpid(),'phase':phase,'time':time.time(),**extra},indent=2)+'\n')
 print(time.strftime('%Y-%m-%d %H:%M:%S'),phase,flush=True)
try:
 record('waiting_current_cohorts')
 while True:
  phase=json.loads((out/'queue_state.json').read_text())['phase']
  if phase=='failed':raise RuntimeError('Primary queue failed; inspect before independent audit')
  if phase=='finished':break
  time.sleep(10)
 for phase,cmd in [('audit_quality',[py,'scripts/audit_entity_trials_20261027.py']),('drain_tests',[py,'-m','pytest','-q','tests','scripts/kaggle'])]:
  record(phase,command=cmd)
  with (out/(phase+'.log')).open('w') as log:subprocess.run(cmd,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
 record('finished',new_experiments_launched=False)
except Exception as exc:
 record('failed',error_type=type(exc).__name__);raise
