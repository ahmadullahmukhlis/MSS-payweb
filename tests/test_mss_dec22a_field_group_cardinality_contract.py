from pyweb import validation_mutually_exclusive_fields as m
import pytest
p={'contact':{'fields':['email','phone'],'minimum':1,'maximum':1}}
data={'email':'x'}

def test_group_policy():
    assert m.group_policy(['a','b'],minimum=1)['maximum']==2

def test_group_policy_inventory():
    assert m.group_policy_inventory(p)['contact']['fields']==('email','phone')

def test_group_policy_violations():
    assert m.group_policy_violations({},p)=={'contact':0}

def test_group_policy_require():
    assert m.group_policy_require(data,p)=={'contact':{'email':'x'}}

def test_group_policy_report():
    assert m.group_policy_report(data,p)['valid']

def test_group_policy_disjoint():
    assert m.group_policy_disjoint(p)['contact']['minimum']==1

def test_group_policy_batch():
    assert m.group_policy_batch([data,{}],p)[1]['valid'] is False

def test_group_policy_require_batch():
    assert len(m.group_policy_require_batch([data],p))==1

def test_group_policy_invalid_indices():
    assert m.group_policy_invalid_indices([data,{}],p)==(1,)

def test_group_policy_dependency():
    assert m.group_policy_dependency(p)(data)=={'contact':{'email':'x'}}

def test_multiple_contacts():
    with pytest.raises(ValueError): m.group_policy_require({'email':'a','phone':'b'},p)
