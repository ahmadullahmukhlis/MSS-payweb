import pytest
from pyweb import http_method_policy_dependency as m
routes={'/a':['GET','POST'],'/b':['DELETE']}

def test_method_safe_subset():
    assert m.method_safe_subset(['POST','GET'])==('GET',)

def test_method_unsafe_subset():
    assert m.method_unsafe_subset(['POST','GET'])==('POST',)

def test_method_idempotent_subset():
    assert m.method_idempotent_subset(['PUT','POST'])==('PUT',)

def test_method_routes_for():
    assert m.method_routes_for(routes,'GET')==('/a',)

def test_method_policy_inventory():
    assert m.method_policy_inventory(routes)=={'GET':1,'POST':1,'DELETE':1}

def test_method_policy_difference():
    assert m.method_policy_difference(routes,{'/a':['GET']})['changed']['/a']['removed']==('POST',)

def test_method_policy_require_allowed():
    assert m.method_policy_require_allowed({'/a':['GET']},['GET'])=={'/a':('GET',)}

def test_method_policy_require_safe():
    assert m.method_policy_require_safe({'/a':['GET']})=={'/a':('GET',)}

def test_method_policy_head_expansion():
    assert m.method_policy_head_expansion(routes)['/a']==('GET','HEAD','POST')

def test_method_policy_audit():
    assert m.method_policy_audit(routes)['non_idempotent_routes']==('/a',)

def test_unsafe_denied():
    with pytest.raises(ValueError): m.method_policy_require_safe(routes)
