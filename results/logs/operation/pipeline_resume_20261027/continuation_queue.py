"""Continue already preregistered cohorts serially, never analyze during captures."""
import json,os,subprocess,time
from pathlib import Path
ROOT=Path('/home/odixe/project/reactive-cyber-deception')
os.chdir(ROOT)
PY='/home/odixe/Tools/miniconda3/envs/rcd/bin/python'
BASE=ROOT/'results/logs/operation/pipeline_resume_20261027'
BASE.mkdir(parents=True,exist_ok=True)
STATE=BASE/'queue_state.json'
env={**os.environ,'PYTHONPATH':'.'}
def state(phase,**extra):
    STATE.write_text(json.dumps({'pid':os.getpid(),'phase':phase,'time':time.time(),**extra},indent=2)+'\n')
    print(time.strftime('%Y-%m-%d %H:%M:%S'),phase,flush=True)
def command(phase,cmd):
    state(phase,command=cmd)
    with (BASE/(phase+'.log')).open('w') as log:
        subprocess.run(cmd,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
def isolated(phase,dest,cmd):
    command(phase,[PY,'scripts/isolated_trial.py','--profile-processes','--out',dest,'--',*cmd])
try:
    state('waiting_headroom')
    cond=ROOT/'results/trial/exp1_tls/headroom_session_20261027/conditions.json'
    while not cond.exists():time.sleep(5)
    result=json.loads(cond.read_text())
    assert result['exit_code']==0 and result['clock_ok'], 'H2 wrapper failed; inspect before next cohort'
    command('analyze_headroom',[PY,'scripts/summarize_pipeline_trials_20261027.py','--experiment','h2'])
    command('import_quality',[PY,'kaggle/eval_notebook.py','--import-dir','kaggle/out/rcd-quality-eval-20261027','--results','results/trial/exp3/quality_eval_20261027'])
    isolated('mqtt_deadline','results/trial/exp1_tls/mqtt_deadline_session_20261027',
             [PY,'scripts/run_pipeline_trials_20261027.py','--experiment','mqtt_deadline','--reps','3'])
    command('analyze_mqtt_deadline',[PY,'scripts/summarize_pipeline_trials_20261027.py','--experiment','mqtt_deadline'])
    isolated('quiet_boot','results/trial/exp2/quiet_console_20261027/boot_session',
             [PY,'scripts/run_quiet_boot_20261027.py','--stage','boot'])
    screen=json.loads((ROOT/'results/trial/exp2/quiet_console_20261027/screen.json').read_text())
    if screen['eligible_for_full']:
        isolated('quiet_full','results/trial/exp2/quiet_console_20261027/full_session',
                 [PY,'scripts/run_quiet_boot_20261027.py','--stage','full'])
    state('finished',quiet_full_eligible=screen['eligible_for_full'],needs_scientific_review=True)
except Exception as exc:
    state('failed',error_type=type(exc).__name__)
    raise
