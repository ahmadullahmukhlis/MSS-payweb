import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.database import Database,Model
from pyweb.watchers import WatcherEntry
from pyweb.pulse_watcher_comparison import Threshold
from pyweb.pulse_watcher_trends import SustainedThreshold,WatcherTrends

@pytest.fixture
def db():
    db=Database("sqlite://")
    Model.metadata.create_all(db.engine,tables=[WatcherEntry.__table__])
    with db.transaction() as s:
        for stamp,outcome,kind,action in [(60,"ok","query","execute"),(120,"error","query","execute"),(180,"error","query","execute"),(240,"error","query","execute"),(300,"ok","query","execute"),(200,"error","private","secret")]:
            s.add(WatcherEntry(correlation="a"*32,kind=kind,action=action,outcome=outcome,slow=False,duration_ms=10,count=2,recorded=stamp))
    yield db
    db.dispose()

def rule(n=2,minimum=1):return SustainedThreshold(Threshold("query","execute","error_rate",.5,minimum),n)
def report(db,rules=(),**options):return WatcherTrends(db,rules).report(**{"minutes":1,"windows":4,"kinds":["query"],"now":299,**options})
def test_boundaries(db):
    r=report(db)
    assert (r["start"],r["end"])==(0,240)
    assert r["series"][0]["windows"][-1]["observations"]==1
def test_empty_windows(db):assert report(db)["series"][0]["windows"][0]["error_rate"] is None
def test_sustained(db):
    r=report(db,[rule()])["thresholds"][0]
    assert r["states"]==["insufficient-data","normal","breached","breached"]
    assert r["streak"]==2 and r["state"]=="breached"
def test_pending(db):assert report(db,[rule(3)])["thresholds"][0]["state"]=="pending"
def test_minimum(db):assert report(db,[rule(minimum=2)])["thresholds"][0]["state"]=="insufficient-data"
def test_recovery(db):
    r=report(db,[rule()],now=360)["thresholds"][0]
    assert r["state"]=="normal" and r["streak"]==0 and r["longest_streak"]==3
def test_window_budget(db):
    with pytest.raises(ValueError):report(db,minutes=1440,windows=100)
def test_duplicate_rule(db):
    with pytest.raises(ValueError):WatcherTrends(db,[rule(),rule(3)])
def test_authorization(db):
    with pytest.raises(PermissionError):WatcherTrends(db).authorized_report("actor",lambda a,k:k=="query",kinds=["query","mail"])
def test_http(db):
    app=FastAPI();app.include_router(WatcherTrends(db).router(lambda:"actor",lambda a,k:k=="query"))
    with TestClient(app) as c:
        r=c.get("/pulse/watcher-trends",params={"kind":"query"})
        assert r.status_code==200 and r.headers["cache-control"]=="private, no-store"
        assert c.get("/pulse/watcher-trends",params={"kind":"mail"}).status_code==403
