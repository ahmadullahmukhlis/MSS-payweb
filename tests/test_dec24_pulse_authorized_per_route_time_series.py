import pytest
from pyweb import Database
from pyweb.request_diagnostics import RequestEntry
from pyweb.pulse_series import route_series
from sqlalchemy import event

@pytest.fixture
def db():
    db=Database("sqlite://")
    RequestEntry.__table__.create(db.engine)
    with db.transaction() as s:
        for i,(route,stamp,status,incomplete) in enumerate([
            ("/a",600,200,False),("/a",899,503,True),("/a",900,200,False),
            ("/b",700,200,False),("/a",1001,200,False),("/other",700,200,False)]):
            s.add(RequestEntry(request_id=str(i),route=route,method="GET",status=status,
                incomplete=incomplete,duration_ms=10,queries=2,recorded=stamp))
    yield db
    db.engine.dispose()

def test_grouped_route_metrics_and_zero_buckets(db):
    calls=[]
    def observe(conn,cursor,statement,parameters,context,executemany):
        if (context.execution_options.get("_pyweb_internal_sqlite_begin") is True
                and statement.strip().upper() in ("BEGIN","BEGIN IMMEDIATE","BEGIN EXCLUSIVE")):
            return
        calls.append(statement)
    event.listen(db.engine,"before_cursor_execute",observe)
    try:r=route_series(db,["/b","/a","/empty"],actor=1,authorize=lambda *a:True,minutes=10,bucket_minutes=5,now=1000)
    finally:event.remove(db.engine,"before_cursor_execute",observe)
    assert len(calls)==1
    assert list(r["routes"])==["/b","/a","/empty"]
    assert r["routes"]["/a"][0]=={"start":600,"requests":2,"errors":1,"incomplete":1,"mean_ms":10.0,"queries":4}
    assert r["routes"]["/a"][1]["requests"]==1
    assert r["routes"]["/empty"][0]["requests"]==0

def test_completed_window_excludes_partial_bucket(db):
    r=route_series(db,["/a"],actor=1,authorize=lambda *a:True,minutes=5,bucket_minutes=5,now=1000,completed_only=True)
    assert r["routes"]["/a"][0]["start"]==600
    assert r["routes"]["/a"][0]["requests"]==2

def test_preflight_and_budget():
    with pytest.raises(PermissionError):route_series(None,["/a","/b"],actor=1,authorize=lambda u,r:r=="/a")
    with pytest.raises(ValueError):route_series(None,["/a","/a"],actor=1,authorize=lambda *a:True)
    with pytest.raises(ValueError):route_series(None,["/"+str(i) for i in range(100)],actor=1,authorize=lambda *a:True,minutes=300,bucket_minutes=1)
