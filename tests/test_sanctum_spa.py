from types import SimpleNamespace
from fastapi import FastAPI,Depends,HTTPException
from fastapi.testclient import TestClient
from pyweb.sanctum_spa import stateful_dependency
def test_invalid_bearer_never_falls_back():
    calls=[]
    def current(request):calls.append("session");raise HTTPException(401,"Session absent")
    def bearer(request):calls.append("bearer");raise HTTPException(401,"Invalid bearer")
    auth=SimpleNamespace(sessions=SimpleNamespace(current=current))
    tokens=SimpleNamespace(require=lambda *abilities:bearer)
    dep=stateful_dependency(auth,tokens,origins=["https://example.test"],abilities=["read"],authorize=lambda *a:True)
    app=FastAPI()
    @app.post("/")
    def endpoint(user=Depends(dep)):return user
    with TestClient(app) as c:
        assert c.post("/",headers={"Authorization":"Bearer bad"}).status_code==401
        assert calls==["bearer"]
        assert c.post("/",headers={"Origin":"https://evil.test"}).status_code==403
        assert c.post("/",headers={"Origin":"https://example.test"}).status_code==401
        assert calls==["bearer","session"]
