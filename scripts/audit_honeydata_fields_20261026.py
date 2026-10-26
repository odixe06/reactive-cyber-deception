"""Audit rendered hybrid field validity/diversity without exposing values or changing scores."""
import argparse,hashlib,json,re
from collections import Counter,defaultdict
from pathlib import Path
from rcd.honeydata.sanitize import sanitize,PLACEHOLDER_RE

ROOT=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument('--results',type=Path,default=ROOT/'results/official/exp3/fields_sentence_style')
ap.add_argument('--out',type=Path,default=ROOT/'results/trial/exp3/field_validity_audit_20261026/field_audit.json')
args=ap.parse_args();args.out.parent.mkdir(parents=True,exist_ok=True)
docs={d['doc_id']:d for d in map(json.loads,(ROOT/'data/corpus/docs_v2.jsonl').open())}

def extract(template,output):
    parts=[];end=0;seen={}
    for match in PLACEHOLDER_RE.finditer(template):
        parts.append(re.escape(template[end:match.start()]));ph=match.group(0)
        if ph in seen:parts.append(f'(?P={seen[ph]})')
        else:
            name=f'f{len(seen)}';seen[ph]=name;parts.append(f'(?P<{name}>.*?)')
        end=match.end()
    parts.append(re.escape(template[end:]));m=re.fullmatch(''.join(parts),output,flags=re.S)
    return {ph:m.group(name) for ph,name in seen.items()} if m else None

def luhn(value):
    digits=list(map(int,value));return sum((d*2-9 if d*2>9 else d*2) if i%2==len(digits)%2 else d for i,d in enumerate(digits))%10==0

def valid(typ,value):
    if typ=='EMAIL':return bool(re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',value))
    if typ=='PHONE':
        base=re.split(r'(?:x|ext\.?|extension)\s*\d+\s*$',value,flags=re.I)[0]
        return 7<=len(re.sub(r'\D','',base))<=15
    if typ=='CREDIT_CARD':
        candidates=re.findall(r'\b\d{13,19}\b',value)+re.findall(r'\b(?:\d{4}[ -]){3}\d{4}\b',value)
        return any(luhn(re.sub(r'\D','',s)) for s in candidates) if candidates else None
    return None

rows=[]
for run in [1,2]:
    folder=args.results/f'run{run}/generations'
    for source in sorted(folder.glob('*.jsonl')):
        if 'faithful' in source.stem:continue
        values=defaultdict(list);checks=defaultdict(list);fail=0
        for rec in map(json.loads,source.open()):
            d=docs[rec['doc_id']];template,mapping=sanitize(d['text'],d['pii']);fields=extract(template,rec['output'])
            if fields is None:fail+=1;continue
            for ph,value in fields.items():
                typ=mapping[ph]['type'];values[typ].append(value.strip().lower());ok=valid(typ,value)
                if ok is not None:checks[typ].append(ok)
        stats={}
        for typ,vv in sorted(values.items()):
            counts=Counter(vv)
            stats[typ]={'fields':len(vv),'distinct':len(counts),'distinct_fraction':len(counts)/len(vv),
                        'top5_frequencies':[n for _,n in counts.most_common(5)],
                        'top_value_sha256':hashlib.sha256(counts.most_common(1)[0][0].encode()).hexdigest(),
                        'validity':{'n':len(checks[typ]),'unchecked_fields':len(vv)-len(checks[typ]),'pass_fraction':sum(checks[typ])/len(checks[typ])} if checks[typ] else None}
        row={'run':run,'model':source.stem,'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'extraction_failed_docs':fail,'types':stats};rows.append(row)
        print(run,source.stem,'extraction_fail',fail, json.dumps({k:v for k,v in stats.items() if k in ['EMAIL','PHONE','CREDIT_CARD']}),flush=True)
args.out.write_text(json.dumps({'note':'Only template-preserving hybrids; no raw values. PHONE digits7..15 after optional extension removal is broad plausibility, not country validation; card requires identifiable13..19digit candidate/Luhn, unmatched formats are unchecked rather than invalid. Distinct counts do not prove attacker credibility.','results':rows},indent=2))
