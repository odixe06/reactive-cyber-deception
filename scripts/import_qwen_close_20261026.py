"""Validate/import completed Qwen and constrained pilots; no GPU launch or promotion."""
from pathlib import Path
from collections import Counter
import hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'kaggle'))
from gen_batch_notebook import import_outputs
from rcd.honeydata.ablation import derive
corpus=ROOT/'data/corpus/docs_v2.jsonl';docs={d['doc_id']:d for d in map(json.loads,corpus.open())}
for name in ['qwen3_full_20261026','constrained_json_20261026']:
 trial=ROOT/'results/trial/exp3'/name;manifest=json.loads((trial/'experiment.json').read_text());audit=[];coverage={}
 for job in manifest['jobs']:
  folder=ROOT/job['output_dir'];model=job.get('model','qwen3-8b')
  expected=set(job.get('expected_doc_ids',[])) or {key for key in docs if int(key[1:])%job['shard'][1]==job['shard'][0]}
  for run in [1,2]:
   source=folder/f'{model}__run{run}.jsonl';rows=list(map(json.loads,source.open()));ids=[r['doc_id'] for r in rows]
   assert len(ids)==len(expected) and set(ids)==expected and all(r.get('raw') is not None for r in rows),(source,len(ids),len(expected))
   key=(job.get('strategy','constrained'),model,run);seen=coverage.setdefault(key,set());assert not seen.intersection(ids);seen.update(ids)
   audit.append({'kernel':job['kernel'],'file':str(source.relative_to(ROOT)),'n':len(rows),'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'finish':dict(Counter(r['finish'] for r in rows))})
  logs=trial/'generation_logs'/job['kernel'].split('/')[1];logs.mkdir(parents=True,exist_ok=True)
  for f in folder.glob('*.log'):shutil.copy2(f,logs/f.name)
 for key,seen in coverage.items():assert seen==(set(manifest['selected_ids']) if 'selected_ids' in manifest else set(docs)),key
 (trial/'coverage_audit.json').write_text(json.dumps(audit,indent=2))
 if name.startswith('qwen3'):
  for strategy in ['faithful','fields-json']:
   folders=[ROOT/j['output_dir'] for j in manifest['jobs'] if j['strategy']==strategy]
   import_outputs(folders,trial/'raw'/strategy,strategy,corpus)
  records=[]
  for run in [1,2]:
   dest=trial/f'run{run}/generations';dest.mkdir(parents=True,exist_ok=True)
   source=trial/f'raw/faithful/run{run}/generations/kaggle-vllm__qwen3-8b.jsonl';shutil.copy2(source,dest/'kaggle-vllm__qwen3-8b__faithful.jsonl')
   records.append(derive(trial/f'raw/fields-json/run{run}/generations/kaggle-vllm__qwen3-8b__fields-json.jsonl',dest/'kaggle-vllm__qwen3-8b.jsonl',corpus,'fields-sentence-style'))
 else:
  subset=trial/'corpus_selected.jsonl';subset.write_text(''.join(json.dumps(docs[k])+'\n' for k in manifest['selected_ids']))
  import_outputs([ROOT/j['output_dir'] for j in manifest['jobs']],trial/'raw','fields-json',subset)
  records=[]
  for run in [1,2]:
   for job in manifest['jobs']:
    stem='kaggle-vllm__'+job['model'];records.append(derive(trial/f'raw/run{run}/generations/{stem}__fields-json.jsonl',trial/f'run{run}/generations/{stem}.jsonl',subset,'fields-sentence-style'))
 (trial/'processing_manifest.json').write_text(json.dumps(records,indent=2))
 print(name,'coverage complete; imported/rendered; NOT scored or promoted',flush=True)
