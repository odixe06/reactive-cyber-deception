"""Derive separate typed/entity trials from frozen hybrids; never regenerate LLM output."""
import argparse
import hashlib
import json
import shutil
from collections import Counter
from pathlib import Path

from rcd.honeydata.entity_repair import EntityRepair
from rcd.honeydata.generate import load_done

ROOT=Path('results/trial/exp3')
SOURCES={
 'kaggle-vllm__llama-3-8b-instruct':Path('results/official/exp3/fields_sentence_style'),
 'kaggle-llamacpp__gpt-oss-20b':Path('results/official/exp3/fields_sentence_style'),
 'kaggle-vllm__qwen3-8b':Path('results/official/exp3/qwen3_fields_sentence_style'),
}


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--mode',choices=['typed','entity','entity_normalized'],required=True)
    args=ap.parse_args();root=ROOT/f'{args.mode}_repair_20261027'
    corpus=Path('data/corpus/docs_v2.jsonl');docs={d['doc_id']:d for d in map(json.loads,corpus.open())}
    assert len(docs)==1000
    manifest=[]
    for run in [1,2]:
        dest=root/f'run{run}/generations';dest.mkdir(parents=True,exist_ok=True)
        for stem,source_root in SOURCES.items():
            source=source_root/f'run{run}/generations/{stem}.jsonl';records=load_done(source)
            assert set(records)==set(docs),source
            repair=EntityRepair(registry=args.mode!='typed',canonical_phone=args.mode=='entity_normalized');output=[];totals=Counter();holdout=Counter()
            for key in sorted(docs):
                rec=records[key];text,stats=repair.repair(docs[key],rec['output'])
                model_fields=rec['processing_stats']['model_fields']
                stats['source_model_fields']=model_fields
                # Original hybrid logs counts, not provenance for each field.
                stats['retained_source_model_lower']=max(0,model_fields-(stats['fields']-stats['unchanged_fields']))
                stats['retained_source_model_upper']=min(model_fields,stats['unchanged_fields'])
                totals.update(stats)
                if int(key[1:])>=100:holdout.update(stats)
                output.append({**rec,'output':text,'processing':f'{args.mode}-repair-v1',
                    'entity_repair_stats':stats,'source_processing':rec.get('processing'),
                    'source_output_sha256':hashlib.sha256(rec['output'].encode()).hexdigest()})
            target=dest/(stem+'.jsonl')
            target.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in output))
            shutil.copyfile(source,dest/(stem+'__hybrid-control.jsonl'))
            row={'run':run,'model':stem,'source':str(source),'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
                 'derived_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'docs':len(output),
                 'totals':dict(totals),'holdout900':dict(holdout),
                 'registry_entities':len(repair.entities)}
            manifest.append(row);print(run,stem,dict(totals),flush=True)
        faker=Path('results/official/exp3/fields_sentence_style')/f'run{run}/generations/baseline__faker.jsonl'
        shutil.copyfile(faker,dest/faker.name)
    (root/'processing_manifest.json').write_text(json.dumps({'mode':args.mode,
        'corpus_sha256':hashlib.sha256(corpus.read_bytes()).hexdigest(),'derived':manifest,
        'note':'Frozen hybrid controls,2x1000 each model. Unchanged counts refer to source hybrid, not raw model retention. Registry only PHONE/EMAIL; no cross-field relationship claims. Faker is deterministic, not independent duplicate replicates.'},indent=2))
    snapshot=root/'source';snapshot.mkdir(exist_ok=True)
    paths=[Path(__file__),Path('rcd/honeydata/entity_repair.py'),Path('rcd/honeydata/processing.py'),
           Path('rcd/honeydata/sanitize.py'),Path('rcd/honeydata/evaluate.py')]
    for p in paths:shutil.copyfile(p,snapshot/p.name)
    (root/'source_manifest.json').write_text(json.dumps({str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},indent=2))


if __name__=='__main__':main()
