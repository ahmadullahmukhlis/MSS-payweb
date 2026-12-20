import pytest
from pyweb.oauth_scope_policy import ScopePolicy

def test_required_consent():
    p=ScopePolicy(["read","write"])
    assert p.consent("read write","read",required=["read"])=="read"
    with pytest.raises(PermissionError):p.consent("read write","read",required=["write"])
    with pytest.raises(PermissionError):p.consent("read","read write")
