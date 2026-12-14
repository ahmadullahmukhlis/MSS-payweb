from fastapi import FastAPI,Header
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.request_diagnostics import RequestEntry
from pyweb.watchers import WatcherEntry
from pyweb.telescope_reports_api import reports_router
def test_reports_require_exact_route_or_trace_permission(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"diag.db"))
    for model in (RequestEntry,WatcherEntry):model.__table__.create(db.engine)
    app=FastAPI()
    def current(x_user:int=Header(0)):return x_user
    app.include_router(reports_router(db,current,lambda u,a,k:u==1 and k in ("/orders","a"*32)))
    try:
        with TestClient(app) as c:
            assert c.get("/telescope/reports/slo?route=/orders").status_code==403
            h={"x-user":"1"}
            assert c.get("/telescope/reports/slo?route=/secret",headers=h).status_code==403
            r=c.get("/telescope/reports/slo?route=/orders",headers=h)
            assert r.json()["samples"]==0 and r.headers["cache-control"]=="private, no-store"
            assert c.get("/telescope/reports/query-budget?route=/orders",headers=h).json()["requests"]==0
            assert c.get("/telescope/reports/traces/"+("b"*32)+"/summary",headers=h).status_code==403
            assert c.get("/telescope/reports/traces/"+("a"*32)+"/request",headers=h).json()["request"] is None
    finally:db.engine.dispose()
