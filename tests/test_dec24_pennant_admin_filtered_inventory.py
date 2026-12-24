import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.pennant import Features,Feature
from pyweb.persistent_feature_assignments import FeatureAssignment,Assignments
from pyweb.pennant_admin_api import admin_router

@pytest.fixture
def features(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"flags.db"))
    FeatureAssignment.__table__.create(db.engine)
    flags=Features(db,{"a":Feature(0),"b":Feature(0)})
    for feature,subject,value in [("a","one",True),("a","two",False),("b","one",True)]:
        Assignments(db).set(feature,subject,value)
    yield flags
    db.engine.dispose()

def client(features,authorize):
    app=FastAPI()
    app.include_router(admin_router(features,lambda:1,authorize))
    return TestClient(app)

def test_inventory_filter_and_subjects(features):
    with client(features,lambda *a:True) as c:
        path="/features/admin/a/assignments"
        assert c.get(path,params={"enabled":"true"}).json()["assignments"]==[{"subject":"one","enabled":True}]
        assert c.get(path+"/subjects",params=[("subjects","two"),("subjects","missing")]).json()=={"two":False,"missing":None}

def test_counts_and_authorization(features):
    with client(features,lambda *a:True) as c:
        r=c.get("/features/admin/assignments/counts",params=[("names","a"),("names","b")])
        assert r.status_code==200
        assert r.headers["cache-control"]=="private, no-store"
        assert r.json()=={"a":{"enabled":1,"disabled":1},"b":{"enabled":1,"disabled":0}}
    with client(features,lambda u,action,n,s,e:n=="a") as c:
        assert c.get("/features/admin/assignments/counts",params=[("names","a"),("names","b")]).status_code==403
        assert c.get("/features/admin/b/assignments/subjects",params={"subjects":"one"}).status_code==403

def test_duplicate_selection_rejected(features):
    with client(features,lambda *a:True) as c:
        assert c.get("/features/admin/assignments/counts",params=[("names","a"),("names","a")]).status_code==422
