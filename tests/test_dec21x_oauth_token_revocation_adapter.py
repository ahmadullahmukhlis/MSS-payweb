import asyncio,pytest
from fastapi import FastAPI,HTTPException
from fastapi.testclient import TestClient
from pyweb.oauth_token_revocation_adapter import *
def test_limit():
    with pytest.raises(ValueError):revocation_limit(True)
def test_type():
    with pytest.raises(HTTPException):revocation_content_type("application/json")
def test_parse():
    assert revocation_parse(b"token=abc&token_type_hint=refresh_token")["token"]=="abc"
    with pytest.raises(HTTPException):revocation_parse(b"token=abc&token=")
def test_read():
    class R:
        headers={"content-type":"application/x-www-form-urlencoded"}
        async def stream(self):yield b"token=abc"
    assert asyncio.run(revocation_read(R()))["token"]=="abc"
def test_client():
    with pytest.raises(HTTPException):revocation_require_client(None)
def test_response():assert revocation_response().headers["cache-control"]=="no-store"
def test_callbacks():
    with pytest.raises(TypeError):revocation_callbacks(None,lambda:None)
def test_execute():
    calls=[]
    assert asyncio.run(revocation_execute(lambda *a:calls.append(a),1,{"token":"abc","token_type_hint":None})).status_code==200
    assert calls==[(1,"abc",None)]
def test_router():
    app=FastAPI();calls=[];app.include_router(strict_revocation_router(lambda:1,lambda *a:calls.append(a)))
    assert TestClient(app).post("/oauth/revoke",data={"token":"abc"}).status_code==200
    assert calls==[(1,"abc",None)]
def test_install():
    app=FastAPI();install_strict_revocation(app,lambda:1,lambda *_:None)
    with pytest.raises(ValueError):install_strict_revocation(app,lambda:1,lambda *_:None)
