"""Opt-in Exp3 quality trials: typed repair and source-entity consistent replacements."""
import hashlib
import json
import re

from faker import Faker

from .processing import render_fields
from .sanitize import PLACEHOLDER_RE, sanitize


def extract_values(template, output):
    parts=[];last=0;names={}
    for match in PLACEHOLDER_RE.finditer(template):
        ph=match.group(0);parts.append(re.escape(template[last:match.start()]))
        if ph in names:parts.append(f'(?P={names[ph]})')
        else:
            name=f'f{len(names)}';names[ph]=name;parts.append(f'(?P<{name}>.*?)')
        last=match.end()
    parts.append(re.escape(template[last:]));match=re.fullmatch(''.join(parts),output,flags=re.S)
    if match is None:raise ValueError('Input must preserve the exact sanitized template and repeated entities')
    return {ph:match.group(name) for ph,name in names.items()}


def valid_field(kind, value):
    if kind=='EMAIL':return bool(re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',value))
    if kind=='PHONE':
        base=re.split(r'(?:x|ext\.?|extension)\s*\d+\s*$',value,flags=re.I)[0]
        return 7<=len(re.sub(r'\D','',base))<=15
    if kind=='CREDIT_CARD':
        candidates=re.findall(r'\b\d{13,19}\b',value)+re.findall(r'\b(?:\d{4}[ -]){3}\d{4}\b',value)
        if not candidates:return None  # Unrecognized format remains unchecked, not silently valid.
        for item in candidates:
            digits=list(map(int,re.sub(r'\D','',item)))
            total=sum((2*d-9 if 2*d>9 else 2*d) if i%2==len(digits)%2 else d for i,d in enumerate(digits))
            if total%10==0:return True
        return False
    return None


class EntityRepair:
    """One instance per model/run; stable doc order, registry only for PHONE and EMAIL."""
    def __init__(self, registry=False, canonical_phone=False):
        self.registry=registry;self.entities={};self.owners={};self.fake=Faker('en_US')
        self.canonical_phone=canonical_phone

    def owner_key(self, kind, value):
        if self.canonical_phone and kind=='PHONE':
            parts=re.split(r'(?:x|ext\.?|extension)\s*(\d+)\s*$',value,flags=re.I)
            value=re.sub(r'\D','',parts[0])+('x'+parts[1] if len(parts)>1 else '')
        return kind,value.strip().casefold()

    def repair(self, doc, output):
        template,mapping=sanitize(doc['text'],doc['pii']);values=extract_values(template,output)
        stats={'fields':len(values),'unchanged_fields':0,'faker_replacements':0,'registry_reuses':0,
               'invalid_fields':0,'collision_fields':0,'unchecked_fields':0}
        for ph in sorted(values):
            original=values[ph];info=mapping[ph];kind=info['type']
            key=hashlib.sha256((kind+'\0'+info['value'].replace('.','')).encode()).hexdigest()
            use_registry=self.registry and kind in {'PHONE','EMAIL'}
            valid=valid_field(kind,original)
            stats['invalid_fields']+=valid is False;stats['unchecked_fields']+=valid is None
            owner=self.owners.get(self.owner_key(kind,original))
            collision=use_registry and owner is not None and owner!=key
            stats['collision_fields']+=bool(collision)
            value=original
            if use_registry and key in self.entities:
                value=self.entities[key];stats['registry_reuses']+=1
            elif valid is False or collision:
                for attempt in range(100):
                    self.fake.seed_instance('entity-repair-v1:'+key+':'+str(attempt))
                    value={'PHONE':self.fake.phone_number,'EMAIL':self.fake.email,
                           'CREDIT_CARD':self.fake.credit_card_full}[kind]().strip()
                    if not re.search(r'[.!?](?:\s|$)',info['value']):
                        value=re.sub(r'[.!?](?=\s|$)','',value)
                    acceptable=(valid_field(kind,value) is not False and len(value.splitlines())==len(info['value'].splitlines())
                        and not any(x['value'] in value for x in mapping.values())
                        and value not in [v for k,v in values.items() if k!=ph])
                    if use_registry:acceptable &= self.owners.get(self.owner_key(kind,value),key)==key
                    if acceptable:break
                else:raise ValueError(f'No valid unique replacement for {doc["doc_id"]}/{ph}')
                stats['faker_replacements']+=1
            if use_registry:
                self.entities[key]=value;self.owners[self.owner_key(kind,value)]=key
            values[ph]=value;stats['unchanged_fields']+=value==original
        # Existing renderer preserves repeated placeholders, checks distinct fields and literal overlap.
        return render_fields(json.dumps(values),template,mapping),stats
