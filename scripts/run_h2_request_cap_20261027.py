"""Control-only mechanism check: nginx 1.18 HTTP/2 request cap, fixed 53.64Mbit."""
import hashlib
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

from rcd.netexp import run_exp1_tls as runner

OUT=Path('results/trial/exp1_tls/h2_request_cap_20261027')


def main():
    paths=[Path(__file__),Path('lab/exp1_tls.py'),Path('lab/exp1_tls_proxy.py'),
        Path('controller/config/exp1_tls_proxy_fast_ctrl.yaml'),Path('rcd/netexp/run_exp1_tls.py')]
    hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    source=OUT/'source';source.mkdir(parents=True,exist_ok=True)
    for p in paths:shutil.copyfile(p,source/p.name)
    (OUT/'source_manifest.json').write_text(json.dumps({'sha256':hashes,
        'images':subprocess.check_output(['docker','image','inspect','rcd/lab:dev','rcd/controller:dev','rcd/ids:dev','--format','{{.Id}}'],text=True).splitlines()},indent=2)+'\n')
    os.environ.update(CONTROLLER_CPU_QUOTA='0',CONTROLLER_CPU_PERIOD='100000',CONTROLLER_MEM='0')
    original=runner.sh
    try:
        for rep in [1,2]:
            for cap in ([1000,100000] if rep==1 else [100000,1000]):
                dest=OUT/str(cap)/f'h2_r{rep}'
                assert not dest.exists(),f'Preserve existing evidence: {dest}'
                assert all(hashlib.sha256(p.read_bytes()).hexdigest()==hashes[str(p)] for p in paths)
                def sh(cmd,*args,**kwargs):
                    if 'python3 /work/lab/exp1_tls_proxy.py' in cmd:
                        cmd=cmd.replace('docker exec ',f'docker exec -e RCD_H2_MAX_REQUESTS={cap} ',1)
                    return original(cmd,*args,**kwargs)
                runner.sh=sh
                print(time.strftime('%Y-%m-%d %H:%M:%S'),'request_cap',cap,'rep',rep,flush=True)
                run=runner.run_one('h2',rep,45,OUT/str(cap),'exp1_tls_proxy_fast_ctrl.yaml',
                    'exp1_tls_proxy.py --packet-diagnostics --fq-source-only --single-segment --h2-fq-mbps 53.64',
                    16,False,False,True)
                assert (run/'meta.json').exists() and json.loads((run/'meta.json').read_text())['client_exit']==0,run
                config=subprocess.check_output(['docker','exec','rcd-lab','cat','/dev/shm/rcd-svc/nginx.conf'],text=True)
                (run/'nginx.conf').write_text(config)
                assert f'http2_max_requests {cap};' in config,run
    finally:
        runner.sh=original
        subprocess.run(['docker','compose','stop','lab','controller','ids'],check=True)


if __name__=='__main__':main()
