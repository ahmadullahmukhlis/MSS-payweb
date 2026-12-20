import pytest
from pyweb.oauth_scope_policy import ScopePolicy
from pyweb.oauth_action_scope_matrix import ActionScopes
def matrix():
    return ActionScopes(ScopePolicy(['read','write','admin']),{'view':['read'],'edit':['read','write']})

def test_single_scope():
    assert matrix().permits('view',['read'])

def test_all_required():
    assert matrix().permits('edit',['read','write'])

def test_missing_scope():
    assert not matrix().permits('edit',['read'])

def test_unknown_action():
    assert not matrix().permits('delete',['admin'])

def test_unknown_scope():
    assert not matrix().permits('view',['read','invalid'])

def test_empty_scope():
    assert not matrix().permits('view',[])

def test_space_delimited():
    assert matrix().permits('edit','read write')

def test_require_denial():
    with pytest.raises(PermissionError): matrix().require('edit',['read'])

def test_require_success():
    assert matrix().require('view',['read'])

def test_empty_rule_rejected():
    with pytest.raises(ValueError): ActionScopes(ScopePolicy(['read']),{'view':[]})
