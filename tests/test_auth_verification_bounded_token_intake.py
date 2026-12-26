from types import SimpleNamespace
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.auth_account_verification_confirmation_api import verification_router

def test_verification_intake():
    calls=[]
    auth=SimpleNamespace(limiter=SimpleNamespace(allow=lambda key:True),accounts=SimpleNamespace(verify_email=calls.append))
    app=FastAPI()
    app.include_router(verification_router(auth))
    client=TestClient(app)
    response=client.post("/auth/email/verify",json={"token":"a"*32})
    assert response.json()=={"verified":True}
    assert response.headers["cache-control"]=="no-store"
    response=client.post("/auth/email/verify",json={"token":"secret"})
    assert response.status_code==422 and "secret" not in response.text
    assert calls==["a"*32]
