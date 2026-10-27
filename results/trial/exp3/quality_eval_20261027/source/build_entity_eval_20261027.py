"""One guarded remote scorer for two repair variants and frozen controls."""
import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'kaggle'))
from eval_notebook import build
from scripts.process_entity_trials_20261027 import SOURCES


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--owner',required=True)
    owner=ap.parse_args().owner;root=ROOT/'results/trial/exp3/quality_eval_20261027'
    manifest=[];models=[]
    for run in [1,2]:
        dest=root/f'run{run}/generations';dest.mkdir(parents=True,exist_ok=True)
        for stem,base in SOURCES.items():
            sources={mode:ROOT/f'results/trial/exp3/{mode}_repair_20261027/run{run}/generations/{stem}.jsonl' for mode in ['typed','entity']}
            sources['hybrid_control']=ROOT/base/f'run{run}/generations/{stem}.jsonl'
            for mode,source in sources.items():
                model=stem+'__'+mode;target=dest/(model+'.jsonl');shutil.copyfile(source,target)
                if model not in models:models.append(model)
                manifest.append({'source':str(source.relative_to(ROOT)),'target':str(target.relative_to(ROOT)),
                                 'sha256':hashlib.sha256(source.read_bytes()).hexdigest()})
        source=ROOT/f'results/official/exp3/fields_sentence_style/run{run}/generations/baseline__faker.jsonl'
        shutil.copyfile(source,dest/source.name)
    models.append('baseline__faker')
    (root/'input_manifest.json').write_text(json.dumps(manifest,indent=2))
    build(owner,[1,2],models,ROOT/'data/corpus/docs_v2.jsonl',root,ROOT/'kaggle/build/quality-eval-20261027',
          45,'rcd-quality-eval-20261027','rcd-quality-data-20261027',1000)


if __name__=='__main__':main()
