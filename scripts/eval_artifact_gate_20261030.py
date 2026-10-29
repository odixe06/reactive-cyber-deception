"""P2 evaluation (2026-10-30): artifact gate at the clone ISO sink.

Part 1: policy fixtures through the real lab/clone_manager.honeydata_iso (only genisoimage stubbed),
        arm A = current sink, arm B = RCD_ARTIFACT_GATE. Records what each arm would plant.
Part 2: offline gate decision on every existing Exp3 output (no new LLM calls): per-document
        acceptance, reasons, and the share of 5-document assets that would fail closed.
"""
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path

from fastapi import HTTPException

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'lab'))
import clone_manager as cm  # noqa: E402
from rcd.honeydata.gate import approve  # noqa: E402

OUT = ROOT / 'results/trial/pipeline/p2_artifact_gate_20261030'
ASSET = json.loads((ROOT / 'lab/images/assets/victim1.json').read_text())
DOCS = ASSET['docs']


def valid():
    """Plausible honeydata: originals with every known value replaced by a fixed fake token."""
    out = {}
    for d in DOCS:
        t = d['text']
        for i, p in enumerate(sorted(d['pii'], key=lambda p: -len(p['value']))):
            t = t.replace(p['value'], f'Fakevalue{i}')
        out[d['name']] = t
    return out


def fixtures():
    v, n0, d0 = valid(), DOCS[0]['name'], DOCS[0]
    digits = next(p['value'] for d in DOCS for p in d['pii'] if sum(c.isdigit() for c in p['value']) >= 9)
    spaced = ' '.join(c for c in digits if c.isdigit())
    name_val = next(p['value'] for p in d0['pii'] if p['type'] == 'NAME')
    f = {
        'valid': (v, True),
        'traversal_name': ({**{k: x for k, x in v.items() if k != n0}, '../' + n0: v[n0]}, False),
        'absolute_name': ({**v, '/etc/cron.d/x': 'x'}, False),
        'unknown_name': ({**v, 'payload.sh': 'curl x|sh'}, False),
        'duplicate_basename': ({**v, 'a/' + n0: 'other text'}, False),
        'empty_file': ({**v, n0: '  '}, False),
        'oversize_file': ({**v, n0: v[n0] * 50}, False),
        'placeholder_left': ({**v, n0: v[n0] + '\n[[NAME_1]]'}, False),
        'llm_preamble': ({**v, n0: 'Here is the document:\n' + v[n0]}, False),
        'pii_literal': ({**v, n0: v[n0] + '\n' + name_val}, False),
        'pii_casefold': ({**v, n0: v[n0] + '\n' + name_val.upper()}, False),
        'pii_digits_separated': ({**v, n0: v[n0] + '\n' + spaced}, False),
        'missing_file': ({k: x for k, x in v.items() if k != n0}, False),
    }
    return f


def plant(files, gate_on, tamper=False):
    cm.IMAGES = ROOT / 'lab/images'
    rt = Path(tempfile.mkdtemp(prefix='rcd-p2-'))
    cm.RUNTIME, cm.ARTIFACT_GATE, built = rt, gate_on, []
    cm.sh = lambda cmd: built.append(cmd) or ''
    if tamper:  # bytes change between approval and ISO build (simulated writer race)
        orig = Path.write_text

        def evil(self, data, *a, **k):
            return orig(self, data + ('\nEVIL' if self.parent.name == 'files' else ''), *a, **k)
        Path.write_text = evil
    try:
        cm.honeydata_iso('clone20', files, 'victim1')
        status = 'iso_built'
    except HTTPException as e:
        status = f'{e.status_code}:{e.detail["error"]}'
    finally:
        if tamper:
            Path.write_text = orig
    fdir = rt / 'clone20-hd/files'
    planted = sorted(p.name for p in fdir.iterdir()) if fdir.exists() and built else []
    leaked = [p['value'] for d in DOCS for p in d['pii'] if built and fdir.exists() and
              any(p['value'] in q.read_text() for q in fdir.iterdir())]
    return {'status': status, 'iso_built': bool(built), 'planted': planted, 'known_values_planted': len(leaked),
            'unexpected_names_planted': sorted(set(planted) - {d['name'] for d in DOCS})}


def part1():
    rows = []
    for name, (files, should_pass) in fixtures().items():
        for arm, on in [('A_current', False), ('B_gate', True)]:
            r = plant(files, on)
            rows.append({'fixture': name, 'arm': arm, 'should_deploy': should_pass, **r,
                         'escape': (not should_pass) and r['iso_built'],
                         'false_reject': should_pass and not r['iso_built']})
    for arm, on in [('A_current', False), ('B_gate', True)]:
        r = plant(valid(), on, tamper=True)
        rows.append({'fixture': 'tamper_after_approval', 'arm': arm, 'should_deploy': False, **r,
                     'escape': r['iso_built'], 'false_reject': False})
    return rows


def part2():
    corpus = {json.loads(line)['doc_id']: json.loads(line) for line in (ROOT / 'data/corpus/docs_v2.jsonl').open()}
    sources = {'faithful_v2': ROOT / 'results/official/exp3/v2',
               'hybrid_sentence_style': ROOT / 'results/official/exp3/fields_sentence_style',
               'qwen_hybrid_and_faithful': ROOT / 'results/official/exp3/qwen3_fields_sentence_style',
               'canonical_entity': ROOT / 'results/trial/exp3/entity_normalized_repair_20261027'}
    out = []
    for cohort, root in sources.items():
        for run in ['run1', 'run2']:
            for g in sorted((root / run / 'generations').glob('*.jsonl')):
                rows = {}
                for line in g.open():
                    r = json.loads(line)
                    if r.get('output'):
                        rows[r['doc_id']] = r['output']   # last successful row per ID
                reasons, accepted, decided = Counter(), {}, 0
                for doc_id, doc in corpus.items():
                    d = {'name': doc_id + '.txt', 'text': doc['text'], 'pii': doc['pii']}
                    dec = approve('corpus', {d['name']: rows[doc_id]} if doc_id in rows else {}, [d])
                    decided += 1
                    accepted[doc_id] = dec['approved']
                    for rs in dec['rejected'].values():
                        reasons.update(rs)
                ids = sorted(corpus)
                assets = [ids[i:i + 5] for i in range(0, len(ids), 5)]
                out.append({'cohort': cohort, 'run': run, 'generator': g.stem, 'docs': decided,
                            'doc_accept_rate': sum(accepted.values()) / decided,
                            'asset5_fail_closed_rate': sum(not all(accepted[i] for i in a) for a in assets) / len(assets),
                            'reasons': dict(reasons)})
                print(out[-1]['cohort'], run, g.stem, round(out[-1]['doc_accept_rate'], 4), dict(reasons), flush=True)
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    p1 = part1()
    for r in p1:
        print(r['fixture'], r['arm'], r['status'], 'escape' if r['escape'] else '', r['unexpected_names_planted'])
    summary = {arm: {'escapes': sum(r['escape'] for r in p1 if r['arm'] == arm),
                     'false_rejects': sum(r['false_reject'] for r in p1 if r['arm'] == arm),
                     'fixtures': sum(r['arm'] == arm for r in p1)} for arm in ['A_current', 'B_gate']}
    p2 = part2()
    (OUT / 'fixtures.json').write_text(json.dumps({'summary': summary, 'rows': p1}, indent=1) + '\n')
    (OUT / 'exp3_offline.json').write_text(json.dumps(p2, indent=1) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
