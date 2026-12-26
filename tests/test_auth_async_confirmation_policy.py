import asyncio
from types import SimpleNamespace
import pytest
from fastapi import HTTPException
from pyweb import auth_password_confirmation_dependency as confirmation

def test_async_policy(monkeypatch):
    calls=[]
    auth=SimpleNamespace(current_user=lambda:None,limiter=SimpleNamespace(allow=lambda key:True))
    monkeypatch.setattr(confirmation,"confirmation_execute",lambda auth,user,data,**options:calls.append(user) or user)
    async def authorize(user):return user["id"]==1
    callback=confirmation.confirmation_async_policy_dependency(auth,authorize)
    data=confirmation.Confirmation(password="test")
    with pytest.raises(HTTPException) as exc:asyncio.run(callback(data,{"id":2}))
    assert exc.value.status_code==403 and not calls
    assert asyncio.run(callback(data,{"id":1}))=={"id":1}
    assert calls==[{"id":1}]
