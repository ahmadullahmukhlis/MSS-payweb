import pytest
from unittest.mock import Mock
from pyweb import jetstream_permissions as m
@pytest.fixture
def p():return m.TeamPermissions({'owner':['read','write'],'admin':['read','write'],'member':['read']})

def test_team_permission_policy(p):
    assert m.team_permission_policy(p)['member']==('read',)

def test_team_permission_selection(p):
    with pytest.raises(ValueError):m.team_permission_selection(p,['unknown'])

def test_team_roles_for(p):
    assert m.team_roles_for(p,['write'])==('owner','admin')

def test_team_role_missing(p):
    assert m.team_role_missing(p,'member',['write'])==('write',)

def test_team_policy_restrict(p):
    assert m.team_policy_restrict(p,['read']).catalog==frozenset(['read'])

def test_team_policy_intersect(p):
    assert m.team_policy_intersect(p,p).catalog==p.catalog

def test_team_policy_changes(p):
    assert m.team_policy_changes(p,m.team_policy_restrict(p,['read']))['admin']['removed']==('write',)

def test_team_require_policy(p):
    with pytest.raises(RuntimeError):m.team_require_policy(p,Mock(in_transaction=lambda:False),1,2,['read'])

def test_team_authorized_operation(p):
    with pytest.raises(TypeError):m.team_authorized_operation(p,None,1,2,['read'],None)

def test_team_permission_transaction(p):
    with pytest.raises(ValueError):m.team_permission_transaction(p,None,1,2,['bad'],lambda *a:None)
