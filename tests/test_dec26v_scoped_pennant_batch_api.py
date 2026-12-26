import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.database import Database,Model
from pyweb.pennant import Feature
from pyweb.pennant_scoped_features import ScopedFeatures,ScopedFeatureAssignment
from pyweb.pennant_scoped_admin import scoped_admin_router

@pytest.fixture
def service(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"flags.db"))
    Model.metadata.create_all(db.engine,tables=[ScopedFeatureAssignment.__table__])
    flags=ScopedFeatures(db,{"a":Feature(),"b":Feature()},namespace="one")
    actor=["admin"]
    app=FastAPI()
    app.include_router(scoped_admin_router(flags,lambda:actor[0],lambda user,ns,action,f,s,v:user=="admin" and ns=="one" and s!="denied"))
    with TestClient(app) as client:yield client,flags,actor
    db.dispose()

def change(feature="a",subject="u",expected=None,replacement=True):
    return dict(feature=feature,subject=subject,expected=expected,replacement=replacement)

def send(c,*changes):return c.post("/features/scoped-admin/compare-batch",json={"changes":changes})

def state(f,feature="a",subject="u"):
    return f.inspect(feature,subject,actor="admin",authorize=lambda *a:True)

def test_insert_batch(service):
    c,f,_=service
    assert send(c,change(),change("b",subject="v")).json()=={"changed":2,"namespace":"one"}
    assert state(f) and state(f,"b","v")

def test_mixed_transition(service):
    c,f,_=service;send(c,change(),change("b"))
    assert send(c,change(expected=True,replacement=False),change("b",expected=True,replacement=None)).status_code==200
    assert state(f) is False and state(f,"b") is None

def test_conflict_rolls_back(service):
    c,f,_=service;send(c,change("b"))
    assert send(c,change(),change("b")).status_code==409
    assert state(f) is None

def test_policy_preflight(service):
    c,f,_=service
    assert send(c,change(),change("b",subject="denied")).status_code==403
    assert state(f) is None

def test_anonymous(service):
    c,f,actor=service;actor[0]=None
    assert send(c,change()).status_code==401

def test_duplicate(service):
    c,f,_=service
    assert send(c,change(),change(replacement=False)).status_code==422
    assert state(f) is None

def test_boolean_strict(service):
    c,f,_=service
    assert send(c,change(replacement=1)).status_code==422

def test_namespace_injection(service):
    c,f,_=service
    assert send(c,{**change(),"namespace":"two"}).status_code==422

def test_empty_and_oversize(service):
    c,f,_=service
    assert send(c).status_code==422
    assert send(c,*(change(subject=str(i)) for i in range(101))).status_code==422

def test_private_duplicate_json(service):
    c,f,_=service
    response=c.post("/features/scoped-admin/compare-batch",content=b'{"changes":[],"changes":[]}',headers={"Content-Type":"application/json"})
    assert response.status_code==400 and response.headers["cache-control"]=="private, no-store"
