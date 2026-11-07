"""Audit must catch semantic collisions hidden by differently formatted values."""
from scripts.audits.audit_entity_trials_20261027 import quality


def phone_doc(value):
    return {'text': f'Contact {value}.', 'pii': [{'type': 'PHONE', 'value': value}]}


def test_audit_detects_same_phone_digits_across_different_source_entities():
    docs = {'a': phone_doc('202-555-0101'), 'b': phone_doc('202-555-0102')}
    records = {'a': {'output': 'Contact 415-555-1234.'},
               'b': {'output': 'Contact (415) 555-1234.'}}
    stats = quality(docs, records)['PHONE']
    assert stats['distinct_surface']==2 and stats['distinct_normalized']==1
    assert stats['normalized_values_shared_by_different_source_entities']==1


def test_audit_does_not_call_format_variants_entity_inconsistency():
    docs = {'a': phone_doc('202-555-0101'), 'b': phone_doc('202-555-0101')}
    records = {'a': {'output': 'Contact 415-555-1234.'},
               'b': {'output': 'Contact (415) 555-1234.'}}
    stats = quality(docs, records)['PHONE']
    assert stats['source_entities']==1 and stats['source_entities_with_multiple_outputs']==0


def test_audit_keeps_unsupported_type_unchecked():
    docs = {'a': {'text': 'Contact Real Name.', 'pii': [{'type': 'PERSON', 'value': 'Real Name'}]}}
    stats = quality(docs, {'a': {'output': 'Contact Fake Name.'}})['PERSON']
    assert stats['unchecked']==1 and stats.get('valid', 0)==0
