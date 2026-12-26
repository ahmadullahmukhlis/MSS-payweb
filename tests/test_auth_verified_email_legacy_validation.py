from types import SimpleNamespace
import pytest
from fastapi import HTTPException
from pyweb import auth_verified_email_dependency as verification

def test_legacy_dependency_validation(monkeypatch):
    calls=[]
    monkeypatch.setattr(verification,"verification_status",lambda auth,uid:calls.append(uid) or True)
    dependency=verification.verified_user(SimpleNamespace(current_user=lambda:None))
    with pytest.raises(HTTPException) as exc:dependency({"id":True})
    assert exc.value.status_code==403
    assert exc.value.headers["Cache-Control"]=="no-store"
    assert calls==[]
    assert dependency({"id":1})=={"id":1}
    assert calls==[1]
