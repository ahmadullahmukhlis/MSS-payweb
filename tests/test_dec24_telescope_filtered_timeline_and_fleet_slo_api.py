import time
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.watchers import WatcherEntry
from pyweb.request_diagnostics import RequestEntry
from pyweb.telescope_reports_api import reports_router

A="a"*32
@pytest.fixture
def db(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"reports.db"))
    for m in (WatcherEntry,RequestEntry):m.__table__.create(db.engine)
    with db.transaction() as s:
        for i,kind,outcome in [(1,"query","ok"),(2,"query","error"),(3,"query","error")]:
            s.add(WatcherEntry(id=i,correlation=A,kind=kind,action="execute",outcome=outcome,
                duration_ms=i,slow=False,status=None,count=1,recorded=100))
        s.add(RequestEntry(request_id="test",route="/a",method="GET",status=503,duration_ms=1,
            queries=0,incomplete=False,recorded=int(time.time())))
    yield db
    db.engine.dispose()

def client(db,authorize):
    app=FastAPI()
    app.include_router(reports_router(db,lambda:1,authorize))
    return TestClient(app)

def test_trace_filtered_page(db):
    with client(db,lambda u,a,k:a=="request_detail" and k==A) as c:
        path=f"/telescope/reports/traces/{A}/events"
        first=c.get(path,params={"outcome":"error","limit":1})
        assert first.status_code==200
        assert first.headers["cache-control"]=="private, no-store"
        assert first.json()["next_after"]==2
        assert [r["id"] for r in first.json()["events"]]==[2]
        second=c.get(path,params={"outcome":"error","after":2,"limit":1})
        assert second.json()["next_after"] is None
        assert [r["id"] for r in second.json()["events"]]==[3]
        assert c.get(path,params={"start":101,"end":100}).status_code==422

def test_fleet_slo_and_insufficient_samples(db):
    with client(db,lambda u,a,k:a=="slo") as c:
        r=c.get("/telescope/reports/slo/fleet",params=[("routes","/a"),("routes","/empty"),("method","GET")])
        assert r.status_code==200
        assert r.json()["summary"]["failed"]==["/a"]
        assert r.json()["summary"]["insufficient"]==["/empty"]
        assert r.json()["routes"]["/a"]["bad"]==1

def test_denial_and_duplicate_selection(db):
    with client(db,lambda u,a,k:k=="/a") as c:
        assert c.get("/telescope/reports/slo/fleet",params=[("routes","/a"),("routes","/b")]).status_code==403
        assert c.get("/telescope/reports/slo/fleet",params=[("routes","/a"),("routes","/a")]).status_code==422
        assert c.get(f"/telescope/reports/traces/{A}/events").status_code==403
