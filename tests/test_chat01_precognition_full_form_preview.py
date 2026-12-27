import pytest
from pyweb.precognition import LiveForm
from fastapi import FastAPI
from fastapi.testclient import TestClient
def test_full_preview():
    app=FastAPI()
    app.include_router(LiveForm({"name":"required"}).router(lambda:1,lambda *a:True,allow_full_preview=True))
    client=TestClient(app)
    assert client.post("/validate",json={"name":"Alice"},headers={"Precognition":"true"}).status_code==204
    assert client.post("/validate",json={},headers={"Precognition":"true"}).status_code==422
def test_require_user():
    app=FastAPI()
    app.include_router(LiveForm({"name":"required"}).router(lambda:None,lambda *a:True,require_user=True))
    assert TestClient(app).post("/validate",json={},headers={"Precognition":"true"}).status_code==403
