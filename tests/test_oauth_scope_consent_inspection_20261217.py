import pytest
from pyweb import oauth_scope_policy as m
def policy():return m.ScopePolicy(["read","write","admin"],defaults=["read"])

def test_allowed_scopes():
    assert policy().allowed_scopes()==("admin","read","write")

def test_default_scopes():
    assert policy().default_scopes()==("read",)

def test_denied_scopes():
    assert policy().denied_scopes("read unknown")==("unknown",)

def test_missing_scopes():
    assert policy().missing_scopes("read","read write")==("write",)

def test_restrict():
    assert policy().restrict("write").default_scopes()==()

def test_scope_string():
    assert policy().scope_string("write read")=="read write"

def test_consent_report():
    assert policy().consent_report("read write","read")["declined"]==("write",)

def test_require_scopes():
    with pytest.raises(PermissionError):
        policy().require_scopes("read","write")

def test_narrow_grant():
    with pytest.raises(PermissionError):
        policy().narrow_grant("read","admin")

def test_scope_change():
    assert policy().scope_change("read","write")["removed"]==("read",)
