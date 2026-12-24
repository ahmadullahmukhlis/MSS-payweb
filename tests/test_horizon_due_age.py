import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb.horizon_due_age import due_age_histogram
from pyweb.horizon_reports_api import reports_router


def setup(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"queue.db"))
    Job.__table__.create(db.engine)
    queue=Queue(db)
    for name in ("a","b","c"):
        queue.register(name,lambda p:None)
    with db.transaction() as s:
        for name,stamp,state in [("a",100,"pending"),("a",90,"pending"),
                                ("a",89,"pending"),("a",70,"pending"),("a",101,"pending"),
                                ("b",50,"pending"),("b",10,"running"),("c",99,"failed")]:
            s.add(Job(name=name,available=stamp,state=state,payload='{"private":"secret"}'))
    return queue


def test_bucket_boundaries(tmp_path):
    q=setup(tmp_path)
    report=due_age_histogram(q,"operator",["a","b","c"],lambda *a:True,boundaries=[10,30],now=100)
    assert report["totals"]==[2,2,1]
    assert report["due"]==5 and report["oldest_due_seconds"]==50
    assert report["jobs"][0]["buckets"]==[2,2,0]
    assert report["jobs"][2]["oldest_due_seconds"] is None
    assert "secret" not in str(report)


def test_invalid_and_denied(tmp_path):
    q=setup(tmp_path)
    with pytest.raises(PermissionError):
        due_age_histogram(q,"operator",["a","b"],lambda u,n:n=="a")
    with pytest.raises(ValueError):
        due_age_histogram(q,"operator",["a"],lambda *a:True,boundaries=[10,10])
    with pytest.raises(ValueError):
        due_age_histogram(q,"operator",["missing"],lambda *a:True)


def test_report_route(tmp_path):
    q=setup(tmp_path)
    app=FastAPI()
    app.include_router(reports_router(q,lambda:"operator",lambda u,action,n:n=="a"))
    client=TestClient(app)
    response=client.get("/horizon/reports/due-age?names=a&boundaries=10&boundaries=30")
    assert response.status_code==200
    assert response.headers["cache-control"]=="private, no-store"
    assert response.json()["jobs"][0]["name"]=="a"
    assert client.get("/horizon/reports/due-age?names=b").status_code==403
