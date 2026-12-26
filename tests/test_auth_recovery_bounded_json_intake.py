from types import SimpleNamespace
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.auth_password_recovery_request_api import recovery_router

def test_recovery_intake():
    issued=[]
    auth=SimpleNamespace(limiter=SimpleNamespace(allow=lambda key:True),accounts=SimpleNamespace(issue_reset_for_email=lambda email:issued.append(email)))
    app=FastAPI()
    app.include_router(recovery_router(auth,lambda *args:None))
    client=TestClient(app)
    response=client.post("/auth/password/forgot",json={"email":"user@example.org"})
    assert response.status_code==202 and response.json()=={"accepted":True}
    assert response.headers["cache-control"]=="no-store"
    response=client.post("/auth/password/forgot",json={"email":"secret","extra":1})
    assert response.status_code>=400
    assert "secret" not in response.text
    assert issued==["user@example.org"]
