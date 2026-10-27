"""Guarded scorer for canonical repair, predecessor, hybrid and Faker controls."""
import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'kaggle'))
from eval_notebook import build
from scripts.process_entity_trials_20261027 import SOURCES


def main():
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument('--owner', required=True)
    owner = ap.parse_args().owner
    root = ROOT/'results/trial/exp3/entity_normalized_repair_20261027'
    assert (root/'quality_audit.json').exists(), 'Full quality gate must pass before scoring'
    manifest = []; models = []
    for run in [1, 2]:
        dest = root/f'run{run}/generations'
        for stem, baseline in SOURCES.items():
            files = {stem: dest/(stem+'.jsonl'),
                stem+'__entity-control': ROOT/f'results/trial/exp3/entity_repair_20261027/run{run}/generations/{stem}.jsonl',
                stem+'__hybrid-control': ROOT/baseline/f'run{run}/generations/{stem}.jsonl'}
            for model, source in files.items():
                target = dest/(model+'.jsonl')
                if source != target: shutil.copyfile(source, target)
                if model not in models: models.append(model)
                manifest.append({'source': str(source.relative_to(ROOT)), 'target': str(target.relative_to(ROOT)),
                    'sha256': hashlib.sha256(source.read_bytes()).hexdigest()})
        faker = dest/'baseline__faker.jsonl'
        manifest.append({'source': str(faker.relative_to(ROOT)), 'target': str(faker.relative_to(ROOT)),
            'sha256': hashlib.sha256(faker.read_bytes()).hexdigest()})
    models.append('baseline__faker')
    (root/'input_manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    build(owner, [1, 2], models, ROOT/'data/corpus/docs_v2.jsonl', root,
        ROOT/'kaggle/build/canonical-eval-20261027', 45,
        'rcd-canonical-eval-20261027', 'rcd-canonical-data-20261027', 1000)
    shutil.copyfile(__file__, root/'source'/Path(__file__).name)


if __name__ == '__main__': main()
