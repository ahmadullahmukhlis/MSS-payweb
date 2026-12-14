from fastapi import FastAPI,Header
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.pennant import Features,Feature
from pyweb.persistent_feature_assignments import FeatureAssignment,Assignments
from pyweb.pennant_explain_api import explanation_router
def test_operator_policy_precedes_subject_lookup(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"flags.db"));FeatureAssignment.__table__.create(db.engine)
    features=Features(db,{"reports":Feature(10000,lambda p:p=="eligible")})
    calls=[];app=FastAPI()
    def current(x_user:int=Header(0)):return x_user
    def resolve(user,subject):calls.append(subject);return "eligible" if subject=="alice" else None
    app.include_router(explanation_router(features,current,resolve,lambda u,n,s:u==1 and s!="private"))
    try:
        with TestClient(app) as c:
            path="/features/explanations/reports";h={"x-user":"1"}
            assert c.get(path+"?subject=alice").status_code==403 and not calls
            assert c.get(path+"?subject=private",headers=h).status_code==403 and not calls
            assert c.get(path+"?subject=alice",headers=h).json()["reason"]=="rollout"
            Assignments(db).set("reports","alice",False)
            assert c.get(path+"?subject=alice",headers=h).json()=={"feature":"reports","active":False,"reason":"override"}
            assert c.get(path+"?subject=missing",headers=h).status_code==404
    finally:db.engine.dispose()
