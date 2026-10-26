"""Build two 2x100 pilots; freeze ID selection and enforce only JSON field schema."""
from pathlib import Path
import sys,json,random,hashlib
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'kaggle'))
import gen_batch_notebook as gen
from rcd.honeydata.sanitize import sanitize
trial=Path(__file__).resolve().parent
old=ROOT/'results/trial/exp3/fields_sentence_style_20261026/run1/generations/kaggle-vllm__llama-3-8b-instruct__sentence-style.jsonl'
excluded={json.loads(line)['doc_id'] for line in old.open()}
corpus=ROOT/'data/corpus/docs_v2.jsonl'
docs={d['doc_id']:d for d in map(json.loads,corpus.open())}
ids=sorted(random.Random(20261026).sample(sorted(set(docs)-excluded),100))
base=ROOT/'kaggle/build/constrained-json-20261026';base.mkdir(parents=True,exist_ok=True)
subset=base/'corpus.jsonl';subset.write_text(''.join(json.dumps(docs[k])+'\n' for k in ids))
gen.WORKER=gen.WORKER.replace('from vllm import LLM, SamplingParams','from vllm import LLM, SamplingParams\nfrom vllm.sampling_params import StructuredOutputsParams')
anchor='seed=run * 100000 + int(q["doc_id"][1:])) for q in chunk]'
assert gen.WORKER.count(anchor)==1
gen.WORKER=gen.WORKER.replace(anchor,'seed=run * 100000 + int(q["doc_id"][1:]),\n                                  structured_outputs=StructuredOutputsParams(json=q["schema"])) for q in chunk]')
compile(gen.WORKER,'constrained_worker','exec')
gen.CHUNK=25
owner='khanhmay0304';jobs=[]
for model,short in [('llama-3-8b-instruct','llama'),('qwen3-8b','qwen')]:
 out=base/short;gen.build(owner,[model],[1,2],subset,out,(0,1),budget=35,strategy='fields-json')
 ds=out/'dataset';rows=list(map(json.loads,(ds/'prompts.jsonl').open()))
 for q in rows:
  _,mapping=sanitize(docs[q['doc_id']]['text'],docs[q['doc_id']]['pii'])
  keys=sorted(mapping)
  q['schema']={'type':'object','properties':{k:{'type':'string','minLength':1} for k in keys},'required':keys,'additionalProperties':False}
 (ds/'prompts.jsonl').write_text(''.join(json.dumps(q)+'\n' for q in rows))
 dslug=f'rcd-constrained-{short}-data-20261026';kslug=f'rcd-constrained-{short}-20261026'
 p=ds/'dataset-metadata.json';meta=json.loads(p.read_text());meta.update(id=f'{owner}/{dslug}',title=dslug);p.write_text(json.dumps(meta,indent=2))
 p=out/'kernel/kernel-metadata.json';meta=json.loads(p.read_text());meta.update(id=f'{owner}/{kslug}',title=kslug,dataset_sources=[f'{owner}/{dslug}']);p.write_text(json.dumps(meta,indent=2))
 jobs.append({'kernel':meta['id'],'model':model,'dataset':f'{owner}/{dslug}','dataset_dir':str(ds.relative_to(ROOT)),'build_dir':str((out/'kernel').relative_to(ROOT)),'output_dir':f'kaggle/out/{kslug}','budget_min':35,'runs':[1,2],'expected_doc_ids':ids})
manifest={'corpus_sha256':hashlib.sha256(corpus.read_bytes()).hexdigest(),'selection_seed':20261026,'excluded_pilot_ids':sorted(excluded),'selected_ids':ids,'n_per_run':100,'runs':[1,2],'params':gen.PARAMS,'chunk':25,'worker_sha256':hashlib.sha256(gen.WORKER.encode()).hexdigest(),'schema':'exact keys, nonempty string values, no extra properties; no type/business guarantees','jobs':jobs,'outside_paper':['new Qwen model','schema constrained decoding','fields renderer and typed fallback','sentence style']}
(trial/'experiment.json').write_text(json.dumps(manifest,indent=2))
print('Two constrained pilots built, 100 fixed IDs outside previous pilot. Not launched.')
