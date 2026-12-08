from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.oauth_token_revocation_adapter import revocation_router

def test_revoke():
    calls=[]
    app=FastAPI()
    app.include_router(revocation_router(lambda:"client",lambda client,token:calls.append((client,token))))
    c=TestClient(app)
    assert c.post("/oauth/revoke",data={"token":"abc"}).status_code==200
    assert calls==[("client","abc")]
    assert c.post("/oauth/revoke",json={"token":"abc"}).status_code==415
