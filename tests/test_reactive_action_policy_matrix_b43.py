import pytest
from pyweb.reactive_action_policy_matrix import ActionPolicy
def policy(loader=lambda u:u): return ActionPolicy({('Counter','reset'):['admin']},loader)

def test_allowed():
    assert policy()(['admin'],'Counter','reset')

def test_denied():
    assert not policy()(['reader'],'Counter','reset')

def test_guest():
    assert not policy()(None,'Counter','reset')

def test_unknown():
    assert not policy()(['admin'],'Counter','missing')

def test_string_roles():
    assert not policy()('admin','Counter','reset')

def test_malformed_loader():
    assert not policy(lambda u:None)(1,'Counter','reset')

def test_loader_skipped():
    assert not policy(lambda u:pytest.fail('loader'))(1,'Counter','missing')

def test_invalid_role():
    with pytest.raises(ValueError): ActionPolicy({('Counter','reset'):['a b']},lambda u:u)

def test_invalid_key():
    with pytest.raises(ValueError): ActionPolicy({'bad':['admin']},lambda u:u)

def test_role_budget():
    assert not policy()(['admin']*129,'Counter','reset')
