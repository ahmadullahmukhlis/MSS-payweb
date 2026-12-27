from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.auth import Auth

def test_registration_and_login_media_type():
    app=FastAPI()
    app.include_router(Auth(None).router)
    client=TestClient(app)
    data={"email":"a@example.com","password":"long-password-123"}
    for path in ("/auth/register","/auth/login"):
        response=client.post(path,json=data,headers={"Content-Type":"text/plain"})
        assert response.status_code in (415,422)
    assert client.post("/auth/register",json=data,headers={"Authorization":"Bearer abc"}).status_code==400
