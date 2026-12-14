import pytest
from pyweb import Database
from pyweb.watchers import WatcherEntry
from pyweb.telescope_trace_summary import trace_summary

def test_trace_summary_respects_identity_and_policy():
    db=Database("sqlite://")
    WatcherEntry.__table__.create(db.engine)
    try:
        with db.transaction() as s:
            for correlation,outcome,ms in [("a"*32,"ok",5),("a"*32,"error",10),("b"*32,"error",100)]:
                s.add(WatcherEntry(correlation=correlation,kind="query",action="execute",outcome=outcome,
                    duration_ms=ms,slow=False,status=None,count=1,recorded=100))
        r=trace_summary(db,1,"a"*32,lambda *args:True)
        assert r["events"]==2 and r["errors"]==1
        assert sum(g["total_duration_ms"] for g in r["groups"])==15
        assert trace_summary(db,1,"c"*32,lambda *args:True)["groups"]==[]
        with pytest.raises(PermissionError):trace_summary(db,1,"a"*32,lambda *args:False)
        with pytest.raises(ValueError):trace_summary(db,1,"invalid",lambda *args:True)
    finally:db.engine.dispose()
