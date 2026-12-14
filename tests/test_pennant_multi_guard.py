import pytest
from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.pennant import Feature,Features
from pyweb.pennant_guard import FeatureContext
from pyweb.pennant_multi_guard import require_features
from pyweb.persistent_feature_assignments import FeatureAssignment,Assignments

def test_composite_route_requirements(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"flags.db"))
    FeatureAssignment.__table__.create(db.engine)
    flags=Features(db,{"a":Feature(10000),"b":Feature(0)})
    app=FastAPI()
    def context():return FeatureContext("u",1)
    @app.get("/all",dependencies=[Depends(require_features(flags,["a","b"],context))])
    def all_route():return {"ok":True}
    @app.get("/any",dependencies=[Depends(require_features(flags,["a","b"],context,mode="any"))])
    def any_route():return {"ok":True}
    try:
        with TestClient(app) as c:
            assert c.get("/all").status_code==404
            assert c.get("/any").status_code==200
            Assignments(db).set("b","u",True)
            assert c.get("/all").status_code==200
        with pytest.raises(ValueError):require_features(flags,[],context)
    finally:db.engine.dispose()
