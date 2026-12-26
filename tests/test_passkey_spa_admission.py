from types import SimpleNamespace
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.passkey_routes import passkey_router

class Limit:
    def allow(self,key):return True

def client(enabled):
    a=SimpleNamespace(spa_sessions=enabled,limiter=Limit(),account_limiter=Limit(),current_user=lambda:{"id":1})
    app=FastAPI();app.include_router(passkey_router(a,object()))
    return TestClient(app)

def test_passkey_login_gated_by_spa_setting():
    c=client(False);p="/auth/passkeys"
    assert c.get(p+"/capabilities").json()=={"enrollment":True,"browser_login":False,"separate_mfa_supported":False}
    for path,body in (("/login/start",{"email":"owner@example.test"}),("/login/finish",{"email":"owner@example.test","ceremony":"a"*43,"credential":{}})):
        result=c.post(p+path,json=body)
        assert result.status_code==404 and "no-store" in result.headers["cache-control"]
        assert "set-cookie" not in result.headers

def test_passkey_login_requires_cookie_mode_and_json():
    c=client(True);p="/auth/passkeys"
    assert c.get(p+"/capabilities").json()["browser_login"]
    for path,body in (("/login/start",{"email":"owner@example.test"}),("/login/finish",{"email":"owner@example.test","ceremony":"a"*43,"credential":{}})):
        result=c.post(p+path,json=body,headers={"Authorization":"Bearer "+"a"*43})
        assert result.status_code==400
        import json
        result=c.post(p+path,content=json.dumps(body))
        assert result.status_code==415
        assert "set-cookie" not in result.headers
