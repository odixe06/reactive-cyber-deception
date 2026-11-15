"""Owner-requested pause after second root has a remotely verified receipt."""
import hashlib,json,subprocess,time
from pathlib import Path
root=Path(__file__).resolve().parents[1]
meta=root/'docs/operation/backup-20261115-full'
name='full_ablation_resume4_kernel43_3600_20261114'
receipt=meta/(name+'.receipt.json')
state=Path('/home/odixe/.codex/long-jobs/jobs/spe-full-backup-parallel-20261115/state.json')
while not receipt.exists():
    s=json.loads(state.read_text())
    assert s['status'] not in ('failed','cancelled','succeeded'), 'Upload job stopped before root2 receipt'
    time.sleep(1)
while True:
    remote=json.loads(subprocess.check_output(['gh','api','repos/odixe06/reactive-cyber-deception/releases/tags/backup-2026-11-15-spe-full']))
    assets={a['name']:a for a in remote['assets']}
    local=json.loads(receipt.read_text())
    expected=local['assets']+[local['manifest'],{'name':receipt.name,'sha256':hashlib.sha256(receipt.read_bytes()).hexdigest(),'size':receipt.stat().st_size}]
    if all(a['name'] in assets and assets[a['name']].get('digest')=='sha256:'+a['sha256'] and assets[a['name']]['size']==a['size'] for a in expected):break
    assert json.loads(state.read_text())['status']=='running', 'Stopped before remote receipt verified'
    time.sleep(2)
subprocess.run(['bash','/home/odixe/.codex/skills/codex-long-jobs/scripts/codex-long-jobs','cancel','--name','spe-full-backup-parallel-20261115'],check=True)
s=json.loads(state.read_text());assert s['status']=='cancelled'
(meta/'pause-after-root2.json').write_text(json.dumps({'status':'PAUSED_AFTER_ROOT2_VERIFIED','root2_assets_verified':len(expected),'upload_job_status':s['status'],'raw_deleted':False,'owner_request':'Stop after root2 then shutdown; do not resume without owner instruction'},indent=2)+'\n')
print('BACKUP_ROOT2_VERIFIED_PAUSED',flush=True)
