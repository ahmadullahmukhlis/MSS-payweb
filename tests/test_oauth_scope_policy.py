import pytest
from pyweb.oauth_scope_policy import ScopePolicy

def test_consent():
    policy=ScopePolicy(["read","write"],defaults=["read"])
    assert policy.request()==frozenset(["read"])
    assert policy.consent("read write","read")=="read"
    assert policy.permits("read","read")
    assert not policy.permits("read","write")
    with pytest.raises(PermissionError): policy.consent("read","write")
    with pytest.raises(PermissionError): policy.request("admin")
