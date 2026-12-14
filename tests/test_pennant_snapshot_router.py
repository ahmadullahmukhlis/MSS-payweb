from fastapi import FastAPI, Header
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.pennant import Feature, Features
from pyweb.pennant_guard import FeatureContext
from pyweb.pennant_snapshot import snapshot_router
from pyweb.persistent_feature_assignments import FeatureAssignment, Assignments
import pytest

def test_allowlist_identity_and_no_cache(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"flags.db"))
    FeatureAssignment.__table__.create(db.engine)
    flags=Features(db, {"visible":Feature(0), "internal":Feature(10000)})
    Assignments(db).set("visible","a",True)
    app=FastAPI()
    def context(x_user:str=Header("")):
        return FeatureContext(x_user, {"id":x_user}) if x_user else None
    app.include_router(snapshot_router(flags,context,exposed=["visible"]))
    try:
        with TestClient(app) as c:
            assert c.get("/features").status_code==401
            r=c.get("/features?subject=b",headers={"x-user":"a"})
            assert r.json()=={"features":{"visible":True}}
            assert r.headers["cache-control"]=="private, no-store"
            assert c.get("/features",headers={"x-user":"b"}).json()=={"features":{"visible":False}}
        with pytest.raises(ValueError): snapshot_router(flags,context,exposed=["missing"])
    finally: db.engine.dispose()
