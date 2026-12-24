import pytest
from types import SimpleNamespace
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.security import digest
from pyweb.passport_machine import MachineCredentials,MachineClient,MachineGrant
from pyweb.passport_introspection import introspection_router

PATH="/oauth/machine/introspect-batch"
SECRET="x"*43
@pytest.fixture
def service(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"grants.db"))
    MachineGrant.__table__.create(db.engine)
    config=MachineClient(digest(SECRET),frozenset({"read"}))
    service=MachineCredentials(db,{"one":config,"two":config},SimpleNamespace(allow=lambda k:True))
    yield service
    db.engine.dispose()

def client(service,enabled=True):
    app=FastAPI()
    app.include_router(introspection_router(service,batch=enabled))
    return TestClient(app)

def test_client_isolation_and_order(service):
    a=service.issue("one",["read"])["access_token"]
    b=service.issue("two",["read"])["access_token"]
    with client(service) as c:
        r=c.post(PATH,auth=("one",SECRET),json={"tokens":[b,a,"invalid",a]})
        assert r.status_code==200
        assert "no-store" in r.headers["cache-control"]
        rows=r.json()["tokens"]
        assert [v["active"] for v in rows]==[False,True,False,True]
        assert rows[1]==rows[3]
        assert "digest" not in rows[1]

@pytest.mark.parametrize("body",[{"tokens":[]},{"tokens":[1]},{"tokens":["x"]*101},{"tokens":["x"*257]},{"tokens":["x"],"extra":True}])
def test_strict_body(service,body):
    with client(service) as c:assert c.post(PATH,auth=("one",SECRET),json=body).status_code==400

def test_auth_rate_limit_and_opt_in(service):
    with client(service) as c:
        assert c.post(PATH,json={"tokens":["x"]}).status_code==401
        service.limiter.allow=lambda k:False
        assert c.post(PATH,auth=("one",SECRET),json={"tokens":["x"]}).status_code==429
    with client(service,False) as c:assert c.post(PATH,json={"tokens":["x"]}).status_code==404

def test_duplicate_json_key(service):
    with client(service) as c:
        r=c.post(PATH,auth=("one",SECRET),content=b'{"tokens":["x"],"tokens":["y"]}',
                 headers={"Content-Type":"application/json"})
        assert r.status_code==400
