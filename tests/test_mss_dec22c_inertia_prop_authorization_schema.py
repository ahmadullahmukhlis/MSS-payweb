from pyweb import inertia_page_prop_projection as m
import pytest
record={'id':1,'name':'a','secret':'x'}
policy={'required':['id'],'optional':['name']}

def test_projection_policy():
    assert m.projection_policy(**policy)['required']==('id',)

def test_projection_apply_policy():
    assert m.projection_apply_policy(record,policy)=={'id':1,'name':'a'}

def test_projection_authorized():
    assert m.projection_authorized(record,policy,actor=1,authorize=lambda a,k:k=='id')=={'id':1}

def test_projection_checked_values():
    assert m.projection_checked_values(record,policy,{'id':lambda v:type(v) is int})['id']==1

def test_projection_batch_authorized():
    assert m.projection_batch_authorized([record],policy,actor=1,authorize=lambda *v:True)==({'id':1,'name':'a'},)

def test_projection_policy_intersection():
    assert m.projection_policy_intersection(policy,{'required':['id']})['optional']==()

def test_projection_policy_restrict():
    assert m.projection_policy_restrict(policy,{'required':['id']})['optional']==()

def test_projection_policy_report():
    assert m.projection_policy_report(record,policy)['excluded_count']==1

def test_projection_policy_json():
    assert m.projection_policy_json(record,policy)=='{"id":1,"name":"a"}'

def test_projection_policy_resolver():
    assert m.projection_policy_resolver(policy)(record)=={'id':1,'name':'a'}

