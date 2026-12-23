import pytest
from pyweb import passport_scope_inventory as m
@pytest.fixture
def row():return {'client_id':'worker','active_tokens':4,'scopes':{'read':4,'write':1,'admin':0}}

def test_validate_scope_inventory(row):
    assert m.validate_scope_inventory(row)==row

def test_scope_coverage(row):
    assert m.scope_coverage(row)['write']==.25

def test_unused_scopes(row):
    assert m.unused_scopes(row)==('admin',)

def test_fully_covered_scopes(row):
    assert m.fully_covered_scopes(row)==('read',)

def test_scope_inventory_diff(row):
    assert m.scope_inventory_diff(row,row)['token_delta']==0

def test_scope_capacity(row):
    assert m.scope_capacity(row,{'write':0})=={'write':1}

def test_require_scope_capacity(row):
    with pytest.raises(ValueError):m.require_scope_capacity(row,{'read':3})

def test_require_unused_scopes(row):
    assert m.require_unused_scopes(row,['admin'])==('admin',)

def test_scope_inventory_report(row):
    assert m.scope_inventory_report(row)['unused']==('admin',)

def test_inspect_scope_capacity(row):
    with pytest.raises(TypeError):m.inspect_scope_capacity(None,None,'worker',None,limits={})
