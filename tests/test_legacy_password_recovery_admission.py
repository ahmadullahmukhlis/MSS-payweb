from types import SimpleNamespace
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.password_recovery import password_recovery_router

class Limiter:
    def __init__(self,allowed=True):self.allowed=allowed;self.keys=[]
    def allow(self,key):self.keys.append(key);return self.allowed
    def retry_after(self,key):return 8

def client(ip=True,account=False,deliver=lambda *a:None):
    auth=SimpleNamespace(limiter=Limiter(ip),account_limiter=Limiter(account))
    app=FastAPI();app.include_router(password_recovery_router(auth,deliver))
    return TestClient(app),auth

P="/auth/password"
def test_fail_closed_ip_and_retry_after():
    c,a=client(ip="truthy")
    result=c.post(P+"/forgot",json={"email":"user@example.test"})
    assert result.status_code==429
    assert result.headers["retry-after"]=="8"
    assert "no-store" in result.headers["cache-control"]

def test_private_generic_account_throttle():
    c,a=client()
    first=c.post(P+"/forgot",json={"email":"USER@example.test"})
    second=c.post(P+"/forgot",json={"email":"user@example.test"})
    assert first.status_code==second.status_code==202
    assert first.json()==second.json()
    assert a.account_limiter.keys[0]==a.account_limiter.keys[1]
    assert "user@example.test" not in a.account_limiter.keys[0]

def test_replaced_shared_backend_is_used():
    c,a=client()
    a.limiter=Limiter(False)
    assert c.post(P+"/forgot",json={"email":"user@example.test"}).status_code==429

def test_credential_validation_redacted():
    c,a=client()
    secret="private-secret-password"
    response=c.post(P+"/reset",json={"token":"not-valid","password":secret,"extra":secret})
    assert response.status_code==422
    assert secret not in response.text and "not-valid" not in response.text
    assert "no-store" in response.headers["cache-control"]

def test_disabled_mail_status():
    c,a=client(deliver=None)
    assert c.get(P+"/status").json()=={"enabled":False}
    assert c.post(P+"/forgot",json={"email":"user@example.test"}).status_code==503
