import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.pennant import Feature,Features
from pyweb.persistent_feature_assignments import FeatureAssignment,Assignments
from pyweb.pennant_explain_api import explanation_router

@pytest.fixture
def flags(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"flags.db"))
    FeatureAssignment.__table__.create(db.engine)
    flags=Features(db,{"a":Feature(10000),"b":Feature(0)})
    Assignments(db).set("a","one",False)
    yield flags
    db.engine.dispose()

def client(flags,authorize,resolve,user=1):
    app=FastAPI()
    app.include_router(explanation_router(flags,lambda:user,resolve,authorize))
    return TestClient(app)

PATH="/features/explanations/matrix"
BODY={"names":["b","a"],"subjects":["one","two"]}

def test_matrix_returns_decision_reasons(flags):
    with client(flags,lambda *a:True,lambda u,s:s) as c:
        r=c.post(PATH,json=BODY)
        assert r.status_code==200
        assert r.headers["cache-control"]=="private, no-store"
        assert r.json()["one"]==[{"feature":"b","active":False,"reason":"rollout"},
                                  {"feature":"a","active":False,"reason":"override"}]
        assert r.json()["two"][1]["active"]

def test_denial_before_resolving_any_subject(flags):
    with client(flags,lambda u,n,s:s=="one",lambda *a:pytest.fail("resolved")) as c:
        assert c.post(PATH,json=BODY).status_code==403

@pytest.mark.parametrize("body",[{"names":["a","a"],"subjects":["one"]},
    {"names":["a"],"subjects":["one","one"]},{"names":["a"],"subjects":[""]}])
def test_invalid_selection(flags,body):
    with client(flags,lambda *a:True,lambda *a:pytest.fail("resolved")) as c:
        assert c.post(PATH,json=body).status_code==422

def test_unknown_feature_or_subject(flags):
    with client(flags,lambda *a:True,lambda *a:None) as c:
        assert c.post(PATH,json=BODY).status_code==404
        assert c.post(PATH,json={"names":["unknown"],"subjects":["one"]}).status_code==404
