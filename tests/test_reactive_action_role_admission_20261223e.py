import pytest
from pyweb import reactive_action_policy_matrix as m
@pytest.fixture
def p():return m.ActionPolicy({('cart','view'):['reader','admin'],('cart','edit'):['admin']},lambda u:u)

def test_action_policy_pairs(p):
    assert m.action_policy_pairs(p)==(('cart','edit'),('cart','view'))

def test_action_policy_roles(p):
    assert m.action_policy_roles(p,'cart','edit')==('admin',)

def test_action_policy_components(p):
    assert m.action_policy_components(p)==('cart',)

def test_action_policy_actions(p):
    assert m.action_policy_actions(p,'cart')==('edit','view')

def test_action_policy_select(p):
    assert not m.action_policy_select(p,[('cart','view')])(['admin'],'cart','edit')

def test_action_policy_restrict(p):
    assert not m.action_policy_restrict(p,['reader'])(['admin'],'cart','edit')

def test_action_policy_intersection(p):
    assert not m.action_policy_intersection(p,m.action_policy_restrict(p,['reader']))(['admin'],'cart','edit')

def test_action_policy_decisions(p):
    assert m.action_policy_decisions(p,['reader'],[('cart','view'),('cart','edit')])=={('cart','view'):True,('cart','edit'):False}

def test_action_policy_require_all(p):
    with pytest.raises(PermissionError):m.action_policy_require_all(p,['reader'],[('cart','edit')])

def test_action_policy_diff(p):
    assert m.action_policy_diff(p,m.action_policy_restrict(p,['reader']))['changed']==(('cart','edit'),('cart','view'))
