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
    f=ScopedFeatures(db,{"a":Feature(),"b":Feature()},namespace="one")
    actor=["admin"]
    def authorize(user,namespace,action,feature,subject,enabled):
        return user=="admin" and namespace=="one" and subject!="private"
    app=FastAPI()
    app.include_router(scoped_admin_router(f,lambda:actor[0],authorize))
    yield TestClient(app),f,actor
    db.dispose()

def post(c,path,**data):return c.post("/features/scoped-admin/"+path,json=data)
def compare(c,**options):
    return post(c,"compare",**{"feature":"a","subject":"u","expected":None,"replacement":True,**options})

def test_create(service):
    c,_,_=service
    assert compare(c).json()=={"changed":True,"namespace":"one"}

def test_inspect(service):
    c,_,_=service;compare(c)
    assert post(c,"inspect",feature="a",subject="u").json()["assignment"] is True

def test_inventory(service):
    c,_,_=service;compare(c)
    assert post(c,"inventory",subject="u",names=["a","b"]).json()["assignments"]=={"a":True,"b":None}

def test_conflict(service):
    c,_,_=service;compare(c)
    assert compare(c,replacement=False).status_code==409

def test_strict_boolean(service):
    c,_,_=service
    assert compare(c,replacement=1).status_code==422

def test_namespace_pinned(service):
    c,f,_=service
    assert compare(c,namespace="two").status_code==422
    compare(c)
    assert f.with_namespace("two").inspect("a","u",actor="admin",authorize=lambda *a:True) is None

def test_denied(service):
    c,_,_=service
    assert compare(c,subject="private").status_code==403

def test_anonymous(service):
    c,_,actor=service;actor[0]=None
    assert compare(c).status_code==401

def test_reset_selected(service):
    c,_,_=service;compare(c);compare(c,feature="b")
    assert post(c,"reset",subject="u",names=["a"]).json()["removed"]==1
    assert post(c,"inventory",subject="u",names=["a","b"]).json()["assignments"]=={"a":None,"b":True}

def test_private_and_duplicate_keys(service):
    c,_,_=service
    response=c.post("/features/scoped-admin/inspect",content=b'{"feature":"a","feature":"b","subject":"u"}',headers={"Content-Type":"application/json"})
    assert response.status_code==400
    assert response.headers["cache-control"]=="private, no-store"
