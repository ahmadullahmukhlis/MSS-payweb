from types import SimpleNamespace
import pytest
from fastapi import HTTPException
from pyweb import auth_mfa_enrollment_status as mfa

def test_private_denial(monkeypatch):
    def deny(*args,**kwargs):raise PermissionError()
    monkeypatch.setattr(mfa,"mfa_require_fresh",deny)
    callback=mfa.mfa_action_dependency(SimpleNamespace(current_user=lambda:None),"transfer",actions={"transfer":120},verify=lambda *args:None,clock=lambda:100)
    with pytest.raises(HTTPException) as exc:callback({"id":1})
    assert exc.value.status_code==403
    assert exc.value.headers["Cache-Control"]=="no-store"
    assert exc.value.headers["Vary"]=="Authorization, Cookie"
