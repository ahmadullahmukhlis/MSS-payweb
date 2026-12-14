from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.breeze_recovery import recovery_router
import pytest

def test_account_workflow_forms():
    app=FastAPI();app.include_router(recovery_router())
    with TestClient(app) as c:
        for page,endpoint in [("register","/auth/register"),("forgot","/account/password/forgot"),("reset","/account/password/reset"),("verify","/account/email/verify")]:
            result=c.get("/breeze/"+page)
            assert result.status_code==200
            assert 'data-target="/api'+endpoint+'"' in result.text
            assert result.headers["referrer-policy"]=="no-referrer"
            assert result.headers["cache-control"]=="no-store"
        script=c.get("/breeze/recovery.js")
        assert script.status_code==200 and "localStorage" not in script.text
    with pytest.raises(ValueError):recovery_router(api_prefix="//evil.example")
