"""Check source-entity identity and typed repair independently of document scores."""
from rcd.honeydata.entity_repair import EntityRepair,valid_field


def doc(identifier,phone):
    return {'doc_id':identifier,'text':f'Contact {phone}; again {phone}.',
            'pii':[{'type':'PHONE','value':phone}]}


def test_registry_distinguishes_entities_and_reuses_same_source_identity():
    repair=EntityRepair(registry=True)
    first,_=repair.repair(doc('d1','202-555-0101'),'Contact 415-555-1234; again 415-555-1234.')
    second,stats=repair.repair(doc('d2','202-555-0102'),'Contact 415-555-1234; again 415-555-1234.')
    repeated,reused=repair.repair(doc('d3','202-555-0101'),'Contact 312-555-9876; again 312-555-9876.')
    assert first!=second and repeated==first
    assert stats['collision_fields']==stats['faker_replacements']==1
    assert reused['registry_reuses']==1


def test_type_only_keeps_valid_repeated_values_and_repairs_invalid_type():
    repair=EntityRepair()
    valid='Contact 415-555-1234; again 415-555-1234.'
    assert repair.repair(doc('d1','202-555-0101'),valid)[0]==valid
    result,stats=repair.repair(doc('d2','202-555-0102'),'Contact badphone; again badphone.')
    assert result!='Contact badphone; again badphone.' and stats['invalid_fields']==1
    assert stats['faker_replacements']==1


def test_card_check_does_not_label_unknown_format_valid():
    assert valid_field('CREDIT_CARD','4111111111111111') is True
    assert valid_field('CREDIT_CARD','4111111111111112') is False
    assert valid_field('CREDIT_CARD','unrecognized card') is None
