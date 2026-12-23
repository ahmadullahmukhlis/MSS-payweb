import pytest
from pyweb.oauth_scope_policy import ScopePolicy
@pytest.fixture
def p(): return ScopePolicy(["read","write","admin"],defaults=["read"])

def test_is_allowed(p):
    assert p.is_allowed('read') and not p.is_allowed('unknown')

def test_optional_scopes(p):
    assert p.optional_scopes()==('admin','write')

def test_without_scopes(p):
    assert p.without_scopes(['admin']).allowed_scopes()==('read','write')

def test_consent_required_report(p):
    assert p.consent_required_report('read write','read','write')['missing_required']==('write',)

def test_grant_matrix(p):
    assert p.grant_matrix('read',{'edit':'write'})['edit']['permitted'] is False

def test_allowed_actions(p):
    assert p.allowed_actions('read',{'view':'read','edit':'write'})==('view',)

def test_denied_actions(p):
    assert p.denied_actions('read',{'view':'read','edit':'write'})==('edit',)

def test_require_action(p):
    assert p.require_action('read',{'view':'read'},'view')

def test_minimum_grant(p):
    assert p.minimum_grant({'view':'read','edit':'write'})==('read','write')

def test_policy_difference(p):
    assert p.policy_difference(p.without_scopes(['admin']))['removed']==('admin',)
