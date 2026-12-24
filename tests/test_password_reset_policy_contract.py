from types import SimpleNamespace
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.auth_password_reset_confirmation_route import reset_router
from pyweb.auth_password_input_policy import PasswordPolicy

def setup(**options):
    calls=[]
    auth=SimpleNamespace(limiter=SimpleNamespace(allow=lambda key:True),
                         accounts=SimpleNamespace(reset_password=lambda *args:calls.append(args)))
    app=FastAPI()
    app.include_router(reset_router(auth,**options))
    return TestClient(app),calls

def test_invalid_credentials_never_echo_secrets():
    c,calls=setup()
    for payload in ({"token":"secret","password":"secret"},
                    {"token":"a"*43,"password":"secret"},
                    {"token":"a"*43,"password":["secret"]}):
        r=c.post("/auth/password/reset",json=payload)
        assert r.status_code==422 and "secret" not in r.text
        assert r.headers["cache-control"]=="no-store"
    assert calls==[]

def test_confirmation_and_blocklist_before_reset():
    c,calls=setup(require_confirmation=True,policy=PasswordPolicy(min_length=20),
                  blocklist=lambda p:p=="blocked long password")
    token="a"*43
    for password,confirmation in (("short password","short password"),
                                  ("blocked long password","blocked long password"),
                                  ("acceptable password long","different password")):
        r=c.post("/auth/password/reset",json={"token":token,"password":password,"confirmation":confirmation})
        assert r.status_code==422
    assert calls==[]
    password="acceptable password long"
    r=c.post("/auth/password/reset",json={"token":token,"password":password,"confirmation":password})
    assert r.status_code==200 and calls==[(token,password)]

def test_strict_admission():
    c,calls=setup()
    r=c.post("/auth/password/reset",content='{"token":"a","token":"b","password":"secret"}',
             headers={"Content-Type":"application/json"})
    assert r.status_code==400 and "secret" not in r.text
    assert c.post("/auth/password/reset",content=b"x"*8193,
                  headers={"Content-Type":"application/json"}).status_code==413
    assert calls==[]

def test_openapi_contains_credential_body():
    c,_=setup(require_confirmation=True)
    schema=c.get("/openapi.json").json()["paths"]["/auth/password/reset"]["post"]["requestBody"]
    assert schema["content"]["application/json"]["schema"]["properties"]["password"]["writeOnly"]
