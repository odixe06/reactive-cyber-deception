"""Guarded GPU scorer for P5 format repair, its canonical-entity parent and Faker, same runtime."""
import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'kaggle'))
from eval_notebook import build
from scripts.run_format_repair_20261030 import MODELS, SRC


def main():
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument('--owner', required=True)
    owner = ap.parse_args().owner
    root = ROOT/'results/trial/exp3/format_repair_20261030'
    assert (root/'comparison.json').exists(), 'Offline P5 run must finish before scoring'
    manifest, models = [], list(MODELS) + [m+'__canonical-control' for m in MODELS] + ['baseline__faker']
    for run in [1, 2]:
        dest = root/f'run{run}/generations'
        for model in MODELS:
            pairs = [(dest/f'{model}.jsonl', dest/f'{model}.jsonl'),
                     (SRC/f'run{run}/generations/{model}.jsonl', dest/f'{model}__canonical-control.jsonl')]
            pairs.append((SRC/f'run{run}/generations/baseline__faker.jsonl', dest/'baseline__faker.jsonl'))
            for source, target in pairs:
                if source != target: shutil.copyfile(source, target)
                manifest.append({'source': str(source.relative_to(ROOT)), 'target': str(target.relative_to(ROOT)),
                    'sha256': hashlib.sha256(source.read_bytes()).hexdigest()})
    (root/'input_manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    build(owner, [1, 2], models, ROOT/'data/corpus/docs_v2.jsonl', root,
        ROOT/'kaggle/build/format-repair-eval-20261030', 35,
        'rcd-format-repair-eval-20261030', 'rcd-format-repair-data-20261030', 1000)


if __name__ == '__main__':
    main()
