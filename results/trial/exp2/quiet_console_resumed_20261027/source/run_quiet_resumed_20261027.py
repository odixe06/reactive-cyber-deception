"""Fresh full paired Exp2 cohort; preserve the interrupted predecessor unchanged."""
import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

from rcd.netexp.run_exp2 import EXP2_GOLDEN, ROOT, run_one

PRIOR = ROOT/'results/trial/exp2/quiet_console_20261027'
TRIAL = ROOT/'results/trial/exp2/quiet_console_resumed_20261027'


def main():
    assert json.loads((PRIOR/'screen.json').read_text())['eligible_for_full']
    frozen = json.loads((PRIOR/'source_manifest.json').read_text())
    for name, expected in frozen.items():
        with (ROOT/name).open('rb') as fh:
            assert hashlib.file_digest(fh, 'sha256').hexdigest() == expected, name
    # Never invoke the base runner's destructive partial-run recovery.
    for mode in ['control', 'quiet']:
        for rep in range(1, 4):
            path = TRIAL/'full'/mode/f'blocking_ack_r{rep}'
            assert not path.exists(), f'Preserve existing evidence; inspect before rerun: {path}'
    TRIAL.mkdir(parents=True, exist_ok=True)
    source = TRIAL/'source'; source.mkdir(exist_ok=True)
    for name in frozen:
        p = ROOT/name
        if p.suffix == '.py' or p.suffix == '.yaml': shutil.copyfile(p, source/p.name)
    shutil.copyfile(__file__, source/Path(__file__).name)
    manifest = {'predecessor': str(PRIOR.relative_to(ROOT)), 'predecessor_sha256': frozen,
        'runner_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'screen': json.loads((PRIOR/'screen.json').read_text()),
        'images': subprocess.check_output(['docker', 'image', 'inspect', 'rcd/lab:dev',
            'rcd/controller:dev', 'rcd/ids:dev', '--format', '{{.Id}}'], text=True).splitlines()}
    (TRIAL/'source_manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    os.environ.update(CONTROLLER_CPU_QUOTA='0', CONTROLLER_CPU_PERIOD='100000', CONTROLLER_MEM='0')
    quiet = '/work/'+str((PRIOR/'raw/boot').relative_to(ROOT))
    try:
        for rep in range(1, 4):
            for mode in (['control', 'quiet'] if rep % 2 else ['quiet', 'control']):
                print('starting', rep, mode, flush=True)
                run = run_one('blocking_ack', rep, 125, TRIAL/'full'/mode,
                    golden_image=EXP2_GOLDEN, direct_boot_dir=quiet if mode=='quiet' else None)
                assert (run/'meta.json').exists(), f'Incomplete run retained: {run}'
    finally:
        subprocess.run(['docker', 'compose', 'stop', 'lab', 'controller', 'ids'], check=True)


if __name__ == '__main__': main()
