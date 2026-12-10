from fastapi import FastAPI,Request
from fastapi.testclient import TestClient
from pyweb.inertia_authenticated_history_policy import PrivateInertia
def test_history():
    app=FastAPI()
    pages=PrivateInertia()
    @app.get("/")
    def index(request:Request):return pages.render(request,"Account",encrypt_history=False)
    assert TestClient(app).get("/",headers={"X-Inertia":"true"}).json()["encryptHistory"] is True
