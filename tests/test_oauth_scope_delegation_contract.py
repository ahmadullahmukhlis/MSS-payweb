import pytest
from pyweb.oauth_scope_policy import ScopePolicy
from pyweb.oauth_scope_delegation_contract import delegate_scopes
def run(**kw):
    opts=dict(granted=['read','write'],requested=['read'],ceiling=['read'])
    opts.update(kw)
    return delegate_scopes(ScopePolicy(['read','write','admin']),**opts)

def test_downscope():
    assert run()=='read'

def test_stable_order():
    assert run(requested=['write','read'],ceiling=['read','write'])=='read write'

def test_parent_escalation():
    with pytest.raises(PermissionError): run(requested=['admin'],ceiling=['admin'])

def test_ceiling_denial():
    with pytest.raises(PermissionError): run(requested=['write'])

def test_required_scope():
    with pytest.raises(PermissionError): run(required=['write'])

def test_required_pass():
    assert run(required=['read'])=='read'

def test_empty_denied():
    with pytest.raises(PermissionError): run(requested=[])

def test_unknown_scope():
    with pytest.raises(PermissionError): run(requested=['unknown'])

def test_explicit_parent():
    with pytest.raises(ValueError): run(granted=None)

def test_duplicate_canonical():
    assert run(requested=['read','read'])=='read'
