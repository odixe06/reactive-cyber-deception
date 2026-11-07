"""Fresh matched H2 rate calibration; no overwrite of partial measurements."""
import hashlib
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

from experiments.exp1_spe.run import run_one

OUT=Path('results/trial/exp1_tls/h2_loadcalibration_20261027')
ARMS={'control52':52.,'calibrated5364':53.64}


def main():
    paths=[Path(__file__),Path('scripts/audits/audit_fresh_h2_ks_20261027.py'),
        Path('scripts/audits/audit_ks_sampling_20261027.py'),Path('scripts/audits/audit_ks_null_20261027.py'),
        Path('lab/exp1_tls_proxy.py'),Path('lab/exp1_tls.py'),
        Path('experiments/exp1_spe/run.py'),Path('rcd/netexp/analyze_exp1_tls.py'),Path('compose.yaml'),
        *sorted(Path('experiments/exp1_spe/trial/proxy_fast').glob('*.yaml'))]
    hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    images=subprocess.check_output(['docker','image','inspect','rcd/lab:dev','rcd/controller:dev','rcd/ids:dev',
        '--format','{{.Id}}'],text=True).splitlines()
    manifest=OUT/'source_manifest.json'
    if manifest.exists():
        prior=json.loads(manifest.read_text())
        assert prior['sha256']==hashes and prior['images']==images,'Cohort sources/images changed'
    else:
        source=OUT/'source';source.mkdir(parents=True,exist_ok=True)
        for p in paths:shutil.copyfile(p,source/p.name)
        manifest.write_text(json.dumps({'sha256':hashes,'images':images,'kernel':os.uname().release,
            'git_head':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()},indent=2)+'\n')
    os.environ.update(CONTROLLER_CPU_QUOTA='0',CONTROLLER_CPU_PERIOD='100000',CONTROLLER_MEM='0')
    try:
        for rep in [1,2,3]:
            for arm,rate in list(ARMS.items())[::1 if rep%2 else -1]:
                phases=[('control',2*rep-1),('redirect',rep),('control',2*rep)]
                if rep==2:phases=[phases[1],phases[0],phases[2]]
                for phase,number in phases:
                    run=OUT/arm/phase/f'h2_r{number}'
                    if (run/'complete.json').exists():continue
                    assert not run.exists(),f'Preserve existing/partial evidence: {run}'
                    assert all(hashlib.sha256(p.read_bytes()).hexdigest()==hashes[str(p)] for p in paths)
                    print(time.strftime('%Y-%m-%d %H:%M:%S'),arm,phase,number,flush=True)
                    run=run_one('h2',number,45,OUT/arm/phase,
                        'experiments/exp1_spe/trial/proxy_fast/control.yaml' if phase=='control' else 'experiments/exp1_spe/trial/proxy_fast/controller.yaml',
                        f'exp1_tls_proxy.py --packet-diagnostics --fq-source-only --single-segment --h2-fq-mbps {rate:g}',
                        16,False,False,True)
                    assert (run/'meta.json').exists(),f'Run incomplete: {run}'
                    meta=json.loads((run/'meta.json').read_text())
                    assert meta['client_exit']==0 and meta['h2_fq_mbps']==rate,(run,meta)
                    fq=json.loads((run/'fq_qdisc.json').read_text())
                    assert len(fq)==1 and fq[0]['kind']=='fq' and fq[0]['options']['maxrate']==round(rate*1e6/8),(run,'runtime FQ rate mismatch')
                    limits={}
                    for role in ['lab','controller','ids']:
                        conf=json.loads(subprocess.check_output(['docker','inspect',f'rcd-{role}',
                            '--format','{{json .HostConfig}}'],text=True))
                        limits[role]={k:conf[k] for k in ['CpuPeriod','CpuQuota','CpusetCpus','Memory','MemorySwap']}
                    (run/'resource_limits.json').write_text(json.dumps(limits,indent=2)+'\n')
                    assert not any(v['CpuQuota']>0 or v['CpusetCpus'] or v['Memory'] for v in limits.values()),limits
                    if phase=='redirect':assert json.loads((run/'migrate.json').read_text().splitlines()[0])['ok'],run
                    (run/'complete.json').write_text(json.dumps({'functional_precheck':True,'rate_mbps':rate})+'\n')
    finally:
        subprocess.run(['docker','compose','stop','lab','controller','ids'],check=True)


if __name__=='__main__':main()
