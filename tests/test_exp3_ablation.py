from datetime import datetime

from experiments.exp3.ablation_derive import frozen_faker_time, no_typed_validation
from rcd.honeydata.entity_repair import EntityRepair, valid_field


def doc(identifier, phone):
    return {'doc_id': identifier, 'text': f'Contact {phone}.',
            'pii': [{'type': 'PHONE', 'value': phone}]}


def test_no_typed_validation_keeps_invalid_value_without_disabling_full_validation():
    d = doc('d1', '202-555-0101')
    out, stats = no_typed_validation().repair(d, 'Contact banana.')
    assert out == 'Contact banana.' and stats['faker_replacements'] == 0
    full, stats = EntityRepair(registry=True, canonical_phone=True).repair(d, 'Contact banana.')
    assert full != out and stats['invalid_fields'] == 1
    assert valid_field('PHONE', 'banana') is False


def test_no_typed_validation_retains_registry_collision_and_reuse():
    repair = no_typed_validation()
    first, second = doc('d1', '202-555-0101'), doc('d2', '202-555-0102')
    repair.repair(first, 'Contact 415-555-1234.')
    out, stats = repair.repair(second, 'Contact (415) 555-1234.')
    assert stats['collision_fields'] == stats['faker_replacements'] == 1
    again, stats = repair.repair(second, 'Contact 312-555-9876.')
    assert again == out and stats['registry_reuses'] == 1


def test_faker_reference_date_restores_namespace_after_context():
    import faker.providers.date_time as dates
    original = dates.datetime
    with frozen_faker_time('2026-10-26T12:00:00+07:00'):
        assert dates.datetime.now().date() == datetime(2026, 10, 26).date()
    assert dates.datetime is original
