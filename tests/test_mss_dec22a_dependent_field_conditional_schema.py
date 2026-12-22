from pyweb import validation_dependent_fields as m
import pytest
rules=[{'field':'email','conditions':{'kind':'email'},'action':'required'},{'field':'phone','conditions':{'kind':'email'},'action':'prohibited'}]
data={'kind':'email','email':'a'}

def test_dependent_rule_document():
    assert m.dependent_rule_document(**rules[0])['mode']=='all'

def test_dependent_rule_inventory():
    assert len(m.dependent_rule_inventory(rules))==2

def test_dependent_rule_active():
    assert m.dependent_rule_active(data,rules[0])

def test_dependent_rule_evaluate():
    assert m.dependent_rule_evaluate(data,rules[0])

def test_dependent_rule_violations():
    assert m.dependent_rule_violations({'kind':'email'},rules)==({'index':0,'field':'email','action':'required'},)

def test_dependent_rule_require():
    assert m.dependent_rule_require(data,rules)==data

def test_dependent_rule_report():
    assert m.dependent_rule_report(data,rules)['active']==(0,1)

def test_dependent_rule_batch():
    assert m.dependent_rule_batch([data,{'kind':'email'}],rules)[1]['valid'] is False

def test_dependent_rule_require_batch():
    assert len(m.dependent_rule_require_batch([data],rules))==1

def test_dependent_rule_validator():
    assert m.dependent_rule_validator(rules)(data)

def test_prohibited_field():
    with pytest.raises(ValueError): m.dependent_rule_require({**data,'phone':'123'},rules)
