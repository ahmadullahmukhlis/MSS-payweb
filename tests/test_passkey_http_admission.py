import pytest
from types import SimpleNamespace
from fastapi import FastAPI,HTTPException
from fastapi.testclient import TestClient
from pyweb.passkey_routes import passkey_router

class Limiter:
    def __init__(self,allowed=True):self.allowed=allowed;self.keys=[]
    def allow(self,key):self.keys.append(key);return self.allowed
    def retry_after(self,key):return 12

def client(ip=True,account=True):
    def current():return {"id":1,"email":"user@example.test"}
    auth=SimpleNamespace(limiter=Limiter(ip),account_limiter=Limiter(account),current_user=current)
    app=FastAPI();app.include_router(passkey_router(auth,object()))
    return TestClient(app),auth

P="/auth/passkeys"
def test_ip_fail_closed():
    c,a=client(ip="truthy")
    result=c.post(P+"/login/start",json={"email":"user@example.test"})
    assert result.status_code==429
    assert result.headers["retry-after"]=="12"
    assert "no-store" in result.headers["cache-control"]

def test_shared_login_account_budget():
    c,a=client(account=False)
    for path,data in (("/login/start",{"email":"USER@example.test"}),("/login/finish",{"email":"user@example.test","ceremony":"a"*43,"credential":{}})):
        result=c.post(P+path,json=data)
        assert result.status_code==429
    assert a.account_limiter.keys[0]==a.account_limiter.keys[1]
    assert "user@example.test" not in a.account_limiter.keys[0]

def test_enrollment_account_budget():
    c,a=client(account=False)
    for path,data in (("/enroll/start",{"password":"example-password"}),("/enroll/finish",{"ceremony":"a"*43,"credential":{}})):
        assert c.post(P+path,json=data).status_code==429
    assert c.request("DELETE",P+"/abc",json={"password":"example-password"}).status_code==429
    assert len(set(a.account_limiter.keys))==3

def test_strict_redacted_payload():
    c,a=client()
    secret="sensitive-password"
    response=c.post(P+"/enroll/start",json={"password":secret,"otp":"abcdef","unknown":secret})
    assert response.status_code==422
    assert secret not in response.text
    assert "no-store" in response.headers["cache-control"]
    assert c.post(P+"/login/start",json={"email":"bad"}).status_code==422
    assert c.post(P+"/enroll/finish",json={"ceremony":"short","credential":{}}).status_code==422
    assert c.post(P+"/enroll/finish",json={"ceremony":"a"*43,"credential":{"data":"x"*65537}}).status_code==400


def test_login_header_admission_and_ip_budget_before_body_validation():
    for path in ("/login/start","/login/finish"):
        c,a=client(ip=False)
        response=c.post(P+path,content=b"invalid")
        assert response.status_code==429
        assert len(a.limiter.keys)==1
        assert not a.account_limiter.keys
        c,a=client()
        response=c.post(P+path,content=b"invalid")
        assert response.status_code==415
        assert len(a.limiter.keys)==1
        assert not a.account_limiter.keys
        assert "no-store" in response.headers["cache-control"]
