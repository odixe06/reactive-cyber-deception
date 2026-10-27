"""Wait for frozen cohorts/boot, then quality audit and preregistered loadcurve."""
import json,os,subprocess,time
from pathlib import Path
ROOT=Path('/home/odixe/project/reactive-cyber-deception');os.chdir(ROOT)
PY='/home/odixe/Tools/miniconda3/envs/rcd/bin/python'
OUT=ROOT/'results/logs/operation/pipeline_resume_20261027'
STATE=OUT/'postqueue_state.json'
env={**os.environ,'PYTHONPATH':'.'}
def state(phase,**extra):
 STATE.write_text(json.dumps({'pid':os.getpid(),'phase':phase,'time':time.time(),**extra},indent=2)+'\n')
 print(time.strftime('%Y-%m-%d %H:%M:%S'),phase,flush=True)
def run(phase,cmd):
 state(phase,command=cmd)
 with (OUT/(phase+'.log')).open('w') as log:subprocess.run(cmd,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
try:
 state('waiting_primary_queue')
 while True:
  current=json.loads((OUT/'queue_state.json').read_text())
  if current['phase']=='failed':raise RuntimeError('Primary queue failed; inspect it before continuing')
  if current['phase']=='finished':break
  time.sleep(10)
 run('post_full_tests',[PY,'-m','pytest','-q','tests','scripts/kaggle'])
 run('audit_quality',[PY,'scripts/audit_entity_trials_20261027.py'])
 run('loadcurve_preflight',[PY,'scripts/run_loadcurve_20261027.py','--stage','preflight'])
 run('loadcurve',[PY,'scripts/isolated_trial.py','--profile-processes','--out',
     'results/trial/exp4/loadcurve_session_20261027/measurement','--',PY,'scripts/run_loadcurve_20261027.py','--stage','run'])
 run('analyze_loadcurve',[PY,'scripts/summarize_loadcurve_20261027.py'])
 state('finished',needs_scientific_review=True)
except Exception as exc:
 state('failed',error_type=type(exc).__name__);raise
