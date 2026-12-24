import pytest
from fastapi import FastAPI,Header,HTTPException
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.watchers import WatcherEntry
from pyweb.request_diagnostics import RequestEntry
from pyweb.telescope_reports_api import reports_router

A,B="a"*32,"b"*32

@pytest.fixture
def db():
    db=Database("sqlite://")
    for model in (WatcherEntry,RequestEntry):model.__table__.create(db.engine)
    with db.transaction() as s:
        s.add(WatcherEntry(correlation=A,kind="query",action="execute",outcome="ok",
            duration_ms=5,slow=False,status=None,count=1,recorded=100))
    yield db
    db.engine.dispose()

def client(db,authorize):
    app=FastAPI()
    def current(x_user:int=Header(0)):
        if not x_user:raise HTTPException(401)
        return x_user
    app.include_router(reports_router(db,current,authorize))
    return TestClient(app)

def test_trace_batch_filters_and_no_store(db):
    with client(db,lambda *a:True) as c:
        response=c.get("/telescope/reports/traces/summary",params=[("correlations",A),("correlations",B),("start",100),("end",101),("kinds","query")],headers={"X-User":"1"})
        assert response.status_code==200
        assert response.headers["cache-control"]=="private, no-store"
        assert response.json()[A]["events"]==1
        assert response.json()[B]["events"]==0

def test_budget_audit_and_empty_data(db):
    with client(db,lambda *a:True) as c:
        response=c.post("/telescope/reports/query-budget/audit",json={"budgets":{"/a":1,"/b":2}},headers={"X-User":"1"})
        assert response.status_code==200
        assert response.json()["totals"]["requests"]==0
        assert response.json()["health"]=={"/a":None,"/b":None}

def test_batch_denial_and_invalid_input(db):
    with client(db,lambda u,a,k:k in (A,"/a")) as c:
        h={"X-User":"1"}
        assert c.get("/telescope/reports/traces/summary",params=[("correlations",A),("correlations",B)],headers=h).status_code==403
        assert c.post("/telescope/reports/query-budget/audit",json={"budgets":{"/a":1,"/b":2}},headers=h).status_code==403
        assert c.post("/telescope/reports/query-budget/audit",json={"budgets":{"/a":True}},headers=h).status_code==422
        assert c.get("/telescope/reports/traces/summary",params={"correlations":A}).status_code==401
