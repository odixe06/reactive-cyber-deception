"""Different PHONE surfaces must not hide the same digits from the registry."""
from rcd.honeydata.entity_repair import EntityRepair, extract_values
from rcd.honeydata.sanitize import sanitize


def document(identifier, phone):
    return {'doc_id': identifier, 'text': f'Contact {phone}.',
            'pii': [{'type': 'PHONE', 'value': phone}]}


def test_canonical_registry_replaces_format_collision_and_reuses_entity():
    repair = EntityRepair(registry=True, canonical_phone=True)
    first = document('d1', '202-555-0101')
    second = document('d2', '202-555-0102')
    repair.repair(first, 'Contact 415-555-1234.')
    output, stats = repair.repair(second, 'Contact (415) 555-1234.')
    template, _ = sanitize(second['text'], second['pii'])
    value = next(iter(extract_values(template, output).values()))
    assert ''.join(c for c in value if c.isdigit()) != '4155551234'
    assert stats['collision_fields'] == stats['faker_replacements'] == 1
    repeated, reuse = repair.repair(second, 'Contact 312-555-9876.')
    assert repeated == output and reuse['registry_reuses'] == 1


def test_canonical_registry_keeps_extensions_distinct():
    repair = EntityRepair(registry=True, canonical_phone=True)
    for i, extension in enumerate(['12', '13']):
        doc = document(f'd{i}', f'202-555-010{i}')
        text = f'Contact 415-555-1234x{extension}.'
        output, stats = repair.repair(doc, text)
        assert output == text and stats['collision_fields'] == 0
