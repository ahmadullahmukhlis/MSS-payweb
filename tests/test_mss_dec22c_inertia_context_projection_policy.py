from pyweb import inertia_request_prop_context as m
import pytest
principal={'id':1,'name':'Ada','secret':'x'}

def test_identity_projection_policy():
    assert m.identity_projection_policy(['id'])['fields']==('id',)

def test_identity_policy_project():
    assert m.identity_policy_project(principal,m.identity_projection_policy(['id']))=={'id':1}

def test_identity_policy_provider():
    assert m.identity_policy_provider(m.identity_projection_policy(['id']),lambda r:principal)(None)=={'auth':{'user':{'id':1}}}

def test_identity_require_fields():
    assert m.identity_require_fields({'id':1},['id'])=={'id':1}

def test_identity_require_types():
    assert m.identity_require_types({'id':1},{'id':int})=={'id':1}

def test_identity_projection_changes():
    assert m.identity_projection_changes(principal,{**principal,'id':2},m.identity_projection_policy(['id']))['changed']==('id',)

def test_identity_policy_props():
    assert m.identity_policy_props(principal,m.identity_projection_policy(['id']))['auth']['user']=={'id':1}

def test_identity_policy_render():
    assert m.identity_policy_render(type('I',(),{'render':lambda self,r,c,p,**kw:p})(),None,'Page',principal=principal,policy=m.identity_projection_policy(['id']),authorize=lambda *a:True)['auth']['user']=={'id':1}

def test_identity_policy_fingerprint():
    assert len(m.identity_policy_fingerprint(principal,m.identity_projection_policy(['id'])))==64

def test_identity_policy_require_unchanged():
    assert m.identity_policy_require_unchanged(principal,principal,m.identity_projection_policy(['id']))=={'id':1}
