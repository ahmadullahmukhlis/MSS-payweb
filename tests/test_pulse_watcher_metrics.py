import pytest
from contextlib import contextmanager
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.watchers import WatcherEntry
from pyweb.pulse_watcher_metrics import WatcherMetrics, watcher_metrics_router


class DB:
    def __init__(self):
        self.engine=create_engine("sqlite://",poolclass=StaticPool,connect_args={"check_same_thread":False})
        WatcherEntry.__table__.create(self.engine)
    @contextmanager
    def transaction(self):
        with Session(self.engine) as s,s.begin():
            yield s


def entry(kind,action,stamp,**kwargs):
    return WatcherEntry(**{"correlation":"a"*32,"kind":kind,"action":action,
        "outcome":"ok","duration_ms":10,"slow":False,"status":None,"count":1,"recorded":stamp,**kwargs})


def test_aggregates_and_bucket_boundaries():
    db=DB()
    with db.transaction() as s:
        s.add_all([entry("query","execute",601,slow=True),
                   entry("query","execute",650,outcome="error",duration_ms=30),
                   entry("cache","put",661,count=3),
                   entry("query","execute",599),
                   entry("query","execute",700),
                   entry("unknown","secret",650)])
    result=WatcherMetrics(db).report(minutes=2,bucket_minutes=1,now=679,kinds=["query","cache"])
    rows={(r["kind"],r["action"]):r for r in result["actions"]}
    assert rows["query","execute"]["observations"]==2
    assert rows["query","execute"]["mean_ms"]==20
    assert rows["query","execute"]["error_observations"]==1
    assert rows["query","execute"]["slow_observations"]==1
    assert rows["cache","put"]["operations"]==3
    assert rows["cache","get"]["observations"]==0
    assert len(result["series"])==4
    assert result["series"][0]["start"]==600
    assert "correlation" not in str(result) and "unknown" not in str(result)


@pytest.mark.parametrize("options",[{"kinds":["invalid"]},{"kinds":["cache","cache"]},
                                   {"minutes":4,"bucket_minutes":3},{"now":-1}])
def test_invalid_report(options):
    with pytest.raises(ValueError):
        WatcherMetrics(DB()).report(**options)


def test_authorized_dashboard():
    db=DB()
    app=FastAPI()
    app.include_router(watcher_metrics_router(db,lambda:"operator",lambda u,a:True))
    client=TestClient(app)
    response=client.get("/pulse/watcher-metrics?kind=cache")
    assert response.status_code==200
    assert response.headers["cache-control"]=="private, no-store"
    assert all(r["kind"]=="cache" for r in response.json()["actions"])
    assert client.get("/pulse/watcher-metrics?kind=unknown").status_code==422
    denied=FastAPI()
    denied.include_router(watcher_metrics_router(db,lambda:None,lambda *a:True))
    assert TestClient(denied).get("/pulse/watcher-metrics").status_code==403
