"""Native-ns capture cohort with unchanged H2 workload and paired fresh controls."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

from rcd.netexp import run_exp1_tls as R

ROOT = R.ROOT/'results/trial/exp1_tls/timestamp_ns_20261027'
BIN = ROOT/'bin'


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--stage', choices=['preflight', 'run'], required=True)
    stage = ap.parse_args().stage
    BIN.mkdir(exist_ok=True)
    wrapper = BIN/'tcpdump'
    wrapper.write_text('#!/bin/sh\nexec /usr/bin/tcpdump --time-stamp-precision=nano "$@"\n')
    wrapper.chmod(0o755)
    if stage=='preflight':
        out = ROOT/'raw/preflight'; out.mkdir(parents=True, exist_ok=True)
        subprocess.run(['docker', 'compose', 'up', '-d', '--no-build', 'lab'], check=True)
        subprocess.run(['docker', 'exec', 'rcd-lab', 'python3', '/work/lab/icmp_paced_probe.py',
            '/work/'+str(out.relative_to(R.ROOT)), '--nano'], check=True, timeout=30)
        subprocess.run(['docker', 'exec', 'rcd-lab', 'chown', '-R', '1000:1000',
            '/work/'+str(out.relative_to(R.ROOT))], check=True)
        import dpkt
        pcap = out/'loopback.pcap'
        assert pcap.read_bytes()[:4] in [b'\x4d\x3c\xb2\xa1', b'\xa1\xb2\x3c\x4d']
        with pcap.open('rb') as fh:
            ticks = [int(t*10**9) for t, _ in dpkt.pcap.Reader(fh)]
        fraction = sum(t%1000!=0 for t in ticks)/len(ticks)
        assert fraction>.1, 'Nano label without demonstrated sub-us precision'
        (ROOT/'preflight.json').write_text(json.dumps({'nano_magic': True, 'sub_us_fraction': fraction,
            'note': 'Software timestamps; precision is not accuracy or a hardware timestamp guarantee.'}, indent=2)+'\n')
        return
    assert (ROOT/'preflight.json').exists(), 'Run preflight first'
    paths = [Path(__file__), wrapper, R.ROOT/'lab/exp1_tls_proxy.py', R.ROOT/'lab/exp1_tls.py',
        R.ROOT/'rcd/netexp/run_exp1_tls.py', R.ROOT/'rcd/netexp/analyze_exp1_tls.py', R.ROOT/'compose.yaml',
        *sorted((R.ROOT/'controller/config').glob('exp1_tls_proxy_fast*.yaml'))]
    hashes = {str(p.relative_to(R.ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    snapshot = ROOT/'source'; snapshot.mkdir(exist_ok=True)
    for p in paths: shutil.copyfile(p, snapshot/p.name)
    (ROOT/'source_manifest.json').write_text(json.dumps({'sha256': hashes,
        'images': subprocess.check_output(['docker', 'image', 'inspect', 'rcd/lab:dev', 'rcd/controller:dev',
            'rcd/ids:dev', '--format', '{{.Id}}'], text=True).splitlines()}, indent=2))
    os.environ.update(CONTROLLER_CPU_PERIOD='100000', CONTROLLER_CPU_QUOTA='0', CONTROLLER_MEM='0')
    original_sh = R.sh

    def sh(cmd, env=None, **kw):
        if 'python3 /work/lab/exp1_tls_proxy.py' in cmd:
            path = '/work/'+str(BIN.relative_to(R.ROOT))+':/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin'
            cmd = cmd.replace('docker exec ', 'docker exec -e PATH='+path+' ', 1)
        return original_sh(cmd, env, **kw)

    R.sh = sh
    try:
        for rep in range(1, 4):
            phases = [('control', 2*rep-1), ('redirect', rep), ('control', 2*rep)]
            if rep==2: phases = [phases[1], phases[0], phases[2]]
            for phase, number in phases:
                assert all(hashlib.sha256(p.read_bytes()).hexdigest()==hashes[str(p.relative_to(R.ROOT))] for p in paths)
                print(time.strftime('%Y-%m-%d %H:%M:%S'), phase, number, flush=True)
                run = R.run_one('h2', number, 45, ROOT/phase,
                    'exp1_tls_proxy_fast_ctrl.yaml' if phase=='control' else 'exp1_tls_proxy_fast.yaml',
                    'exp1_tls_proxy.py --packet-diagnostics --fq-source-only --single-segment', 16, False, False, True)
                assert (run/'meta.json').exists() and json.loads((run/'meta.json').read_text())['client_exit']==0
                for pcap in ['a1.pcap', 'front.pcap']:
                    with (run/pcap).open('rb') as fh: magic = fh.read(4)
                    assert magic in [b'\x4d\x3c\xb2\xa1', b'\xa1\xb2\x3c\x4d'], (run, pcap, 'PATH wrapper not active')
    finally:
        R.sh = original_sh
        subprocess.run(['docker', 'compose', 'stop', 'lab', 'controller', 'ids'], check=True)


if __name__ == '__main__': main()
