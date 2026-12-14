from fastapi import FastAPI,Header
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.pennant import Features,Feature
from pyweb.persistent_feature_assignments import FeatureAssignment
from pyweb.pennant_admin_api import admin_router
def test_assignment_batch_is_atomic_and_policy_gated(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"flags.db"));FeatureAssignment.__table__.create(db.engine)
    features=Features(db,{"reports":Feature(0)})
    app=FastAPI()
    def current(x_user:int=Header(0)):return x_user
    app.include_router(admin_router(features,current,lambda u,a,n,s,e:u==1 and s!="denied"))
    try:
        with TestClient(app) as c:
            h={"x-user":"1"};url="/features/admin/assignments"
            first={"feature":"reports","subject":"alice","enabled":True}
            denied={"feature":"reports","subject":"denied","enabled":True}
            assert c.post(url,json={"changes":[first]}).status_code==403
            assert c.post(url,headers=h,json={"changes":[first,denied]}).status_code==403
            assert c.get("/features/admin/reports/assignments",headers=h).json()["assignments"]==[]
            assert c.post(url,headers=h,json={"changes":[first]}).json()=={"changed":1}
            assert c.get("/features/admin/reports/assignments",headers=h).json()["assignments"]==[{"subject":"alice","enabled":True}]
            first["enabled"]=None
            assert c.post(url,headers=h,json={"changes":[first]}).status_code==200
            assert c.get("/features/admin/reports/assignments",headers=h).json()["assignments"]==[]
    finally:db.engine.dispose()
