"""Fresh matched cohorts for MQTT scheduling and H2 output headroom; serial only."""
import argparse
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path

from rcd.netexp.run_exp1_tls import run_one

ROOT=Path('results/trial/exp1_tls')
ARMS={
    'mqtt':{'mqtt_thread_trace':'', 'mqtt_single_loop':' --mqtt-single-loop'},
    'h2':{'headroom_control':'', 'headroom_0':' --packet-return',
          'headroom_05':' --packet-return --return-headroom .05',
          'headroom_10':' --packet-return --return-headroom .10'},
    'mqtt_deadline':{'mqtt_deadline_control':' --mqtt-single-loop',
                     'mqtt_poll_after':' --mqtt-single-loop --mqtt-poll-after',
                     'mqtt_poll_after_slack':' --mqtt-single-loop --mqtt-poll-after --mqtt-low-slack'},
}


def snapshot(root):
    paths=[Path(__file__),Path('rcd/netexp/mqtt_feed.py'),Path('rcd/netexp/mqtt_timing.py'),
           Path('lab/exp1_tls.py'),Path('lab/exp1_tls_proxy.py'),Path('rcd/netexp/run_exp1_tls.py'),
           Path('rcd/netexp/analyze_exp1_tls.py'),Path('compose.yaml'),
           *sorted(Path('controller/config').glob('exp1_tls_proxy_fast*.yaml'))]
    hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    manifest=root/'source_manifest.json'
    if manifest.exists():
        assert json.loads(manifest.read_text())['source_sha256']==hashes, 'Network sources changed within cohort'
        return
    (root/'source').mkdir(exist_ok=True)
    for p in paths:(root/'source'/p.name).write_bytes(p.read_bytes())
    manifest.write_text(json.dumps({'source_sha256':hashes,'started':time.time(),
        'kernel':os.uname().release,'git_head':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
        'images':subprocess.check_output(['docker','image','inspect','rcd/lab:dev','rcd/controller:dev','rcd/ids:dev',
            '--format','{{.Id}}'],text=True).splitlines()},indent=2))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--experiment',choices=list(ARMS),required=True)
    ap.add_argument('--reps',type=int,default=3)
    ap.add_argument('--start-rep',type=int,default=1)
    args=ap.parse_args();proto='h2' if args.experiment=='h2' else 'mqtt'
    os.environ.update(CONTROLLER_CPU_QUOTA='0',CONTROLLER_CPU_PERIOD='100000',CONTROLLER_MEM='0')
    for rep in range(args.start_rep,args.reps+1):
        for name,flags in list(ARMS[args.experiment].items())[::1 if rep%2 else -1]:
            root=ROOT/f'{name}_20261027';root.mkdir(parents=True,exist_ok=True);snapshot(root)
            phases=[('control',2*rep-1),('redirect',rep),('control',2*rep)]
            if not rep%2:phases=[phases[1],phases[0],phases[2]]
            for phase,number in phases:
                print(time.strftime('%Y-%m-%d %H:%M:%S'),name,phase,number,flush=True)
                dest=root/phase/f'{proto}_r{number}'
                if dest.exists() and not (dest/'meta.json').exists():
                    raise RuntimeError(f'Partial evidence retained: {dest}; inspect before new cohort')
                base=' --packet-diagnostics'
                base += ' --mqtt-nodelay --mqtt-timing' if proto=='mqtt' else ' --fq-source-only --single-segment'
                run=run_one(proto,number,60 if proto=='mqtt' else 45,root/phase,
                    'exp1_tls_proxy_fast_ctrl.yaml' if phase=='control' else 'exp1_tls_proxy_fast.yaml',
                    'exp1_tls_proxy.py'+base+flags,16 if proto=='h2' else 1,False,proto=='mqtt',proto=='h2')
                if not (run/'meta.json').exists():raise RuntimeError(f'Incomplete {run}')
                meta=json.loads((run/'meta.json').read_text())
                assert meta['client_exit']==0, (run,'client failed')
                if proto=='mqtt':
                    assert (run/'publish_timing.csv').exists(), (run,'missing trace')
                    assert 'published 8700 messages' in (run/'client.log').read_text(), (run,'wrong message count')
                    sockets=[json.loads(s) for s in (run/'client.log').read_text().splitlines() if s.startswith('{"event": "publisher_socket"')]
                    assert len(sockets)==1 and sockets[0]['after']==1, (run,'socket/reconnect')
                limits={}
                for role in ('lab','controller','ids'):
                    config=json.loads(subprocess.check_output(['docker','inspect',f'rcd-{role}',
                        '--format','{{json .HostConfig}}'],text=True))
                    limits[role]={k:config[k] for k in ('CpuPeriod','CpuQuota','CpusetCpus','Memory','MemorySwap')}
                (run/'resource_limits.json').write_text(json.dumps(limits,indent=2))
                assert not any(v['CpuQuota']>0 or v['CpusetCpus'] or v['Memory'] for v in limits.values()), (run,limits)
                if phase=='redirect':
                    assert json.loads((run/'migrate.json').read_text().splitlines()[0])['ok'],run
    subprocess.run(['docker','compose','stop','lab','controller','ids'],check=True)


if __name__=='__main__':main()
