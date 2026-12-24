from types import SimpleNamespace
import pytest
from fastapi import Request,HTTPException
from fastapi.testclient import TestClient
from pyweb import Application,Database,Model
from pyweb.auth import Auth
from pyweb.session_flash import SessionFlash

@pytest.fixture
def client(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"flash.db"))
    auth=Auth(db,secure_cookies=False)
    Model.metadata.create_all(db.engine)
    flash=SessionFlash(auth.sessions)
    app=Application()
    app.include_router(auth.router)
    @app.post("/flash/{name}")
    def put(request:Request,name:str):
        flash.put(request,name,"x"*7000)
        return {"ok":True}
    @app.api_route("/flash",methods=["GET","HEAD","OPTIONS"])
    def pull(request:Request):
        if request.method!="GET":return {"value":flash.pull(request,"a")}
        try:return flash.pull_many(request,list("abcde"))
        except ValueError:raise HTTPException(422,"Invalid snapshot") from None
    @app.get("/peek")
    def peek(request:Request):
        try:return flash.peek_many(request,list("abcde"))
        except ValueError:raise HTTPException(422,"Invalid snapshot") from None
    @app.get("/count")
    def count(request:Request):return {"count":flash.count(request)}
    with TestClient(app) as c:
        credentials={"email":"one@example.org","password":"example-password-123"}
        assert c.post("/auth/register",json=credentials).status_code==201
        token=c.post("/auth/session/login",json=credentials).json()["csrf_token"]
        yield c,token
    db.engine.dispose()

def test_batch_budget_does_not_consume_rows(client):
    c,token=client
    for name in "abcde":
        assert c.post("/flash/"+name,headers={"X-CSRF-Token":token}).status_code==200
    assert c.get("/peek").status_code==422
    assert c.get("/flash").status_code==422
    assert c.get("/count").json()=={"count":5}

def test_safe_methods_do_not_consume(client):
    c,token=client
    assert c.post("/flash/a",headers={"X-CSRF-Token":token}).status_code==200
    assert c.head("/flash").status_code==405
    assert c.options("/flash").status_code==405
    assert c.get("/count").json()=={"count":1}
    assert c.get("/flash").json()=={"a":"x"*7000}

def test_duplicate_csrf_headers_denied(client):
    c,token=client
    assert c.post("/flash/a",headers=[("X-CSRF-Token",token),("X-CSRF-Token","bad")]).status_code==403
    assert c.get("/count").json()=={"count":0}
