import pytest
from pyweb.auth_session_revocation_all import revocation_self_apply,revoke_all

def test_confirmation_before_callback():
    calls=[]
    def verify(actor):calls.append(actor);return True
    with pytest.raises(PermissionError):revocation_self_apply(None,{"id":1},confirm=False,reverify=verify)
    with pytest.raises(ValueError):revocation_self_apply(None,{"id":True},confirm=True,reverify=verify)
    assert not calls
    with pytest.raises(ValueError):revoke_all(None,2**63)
