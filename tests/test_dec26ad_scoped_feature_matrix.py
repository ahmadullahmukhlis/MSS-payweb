import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.database import Database,Model
from pyweb.pennant import Feature
from pyweb.pennant_scoped_features import ScopedFeatures,ScopedFeatureAssignment
from pyweb.pennant_scoped_admin import scoped_admin_router

@pytest.fixture
def flags(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"matrix.db"))
    Model.metadata.create_all(db.engine,tables=[ScopedFeatureAssignment.__table__])
    yield ScopedFeatures(db,{"a":Feature(10000,lambda p:p=="eligible"),"b":Feature()},namespace="one")
    db.dispose()

POLICY={"actor":"operator","authorize":lambda *a:True}
def assign(f,subject,feature,value):
    assert f.compare(feature,subject,expected=None,replacement=value,**POLICY)

def test_inventory(flags):
    assign(flags,"u","a",True);assign(flags,"v","b",False)
    assert flags.subject_inventory(["u","v"],**POLICY)=={"u":{"a":True,"b":None},"v":{"a":None,"b":False}}
def test_matrix_isolation(flags):
    assign(flags,"u","a",True)
    assert flags.with_namespace("two").subject_inventory(["u"],**POLICY)=={"u":{"a":None,"b":None}}
def test_denied_preflight(flags):
    def fail(*a):pytest.fail("Unauthorized query")
    flags._matrix_assignments=fail
    with pytest.raises(PermissionError):flags.subject_inventory(["u","v"],actor="operator",authorize=lambda a,ns,op,f,s,v:s=="u")
def test_decisions(flags):
    assign(flags,"u","a",True);assign(flags,"v","a",False)
    r=flags.subject_decisions([("u","ineligible"),("v","eligible"),("w","eligible")],names=["a"])
    assert r=={"u":{"a":{"enabled":False,"reason":"ineligible"}},"v":{"a":{"enabled":False,"reason":"assignment"}},"w":{"a":{"enabled":True,"reason":"rollout"}}}
def test_snapshots(flags):
    assert flags.subject_snapshots([("u","eligible")])=={"u":{"a":True,"b":False}}
def test_summary(flags):
    assign(flags,"u","a",True);assign(flags,"v","a",False)
    assert flags.assignment_summary(["u","v","w"],names=["a"],**POLICY)=={"a":{"enabled":1,"disabled":1,"unassigned":1}}
def test_duplicate_subject(flags):
    with pytest.raises(ValueError):flags.subject_inventory(["u","u"],**POLICY)
def test_matrix_budget(flags):
    with pytest.raises(ValueError):flags.subject_inventory([str(i) for i in range(501)],**POLICY)
def test_http_inventory(flags):
    app=FastAPI();app.include_router(scoped_admin_router(flags,lambda:"operator",lambda *a:True))
    with TestClient(app) as c:
        r=c.post("/features/scoped-admin/subject-inventory",json={"subjects":["u"],"names":["a"]})
        assert r.json()=={"namespace":"one","assignments":{"u":{"a":None}}}
        assert r.headers["cache-control"]=="private, no-store"
def test_http_summary_policy(flags):
    app=FastAPI();app.include_router(scoped_admin_router(flags,lambda:"operator",lambda a,ns,op,f,s,v:s=="u"))
    with TestClient(app) as c:
        assert c.post("/features/scoped-admin/assignment-summary",json={"subjects":["u","v"],"names":["a"]}).status_code==403
        assert c.post("/features/scoped-admin/assignment-summary",json={"subjects":["u"],"names":["a"]}).json()["summary"]["a"]["unassigned"]==1
