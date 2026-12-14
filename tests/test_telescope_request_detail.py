import pytest
from pyweb import Database
from pyweb.request_diagnostics import RequestEntry
from pyweb.watchers import WatcherEntry
from pyweb.telescope_request_detail import request_detail

def test_request_detail_and_background_trace():
    db=Database("sqlite://")
    for model in (RequestEntry,WatcherEntry):model.__table__.create(db.engine)
    try:
        with db.transaction() as s:
            s.add(RequestEntry(request_id="a"*32,route="/orders/{id}",method="GET",status=200,duration_ms=5,queries=1,incomplete=False,recorded=10))
            for c in ("a"*32,"b"*32):
                s.add(WatcherEntry(correlation=c,kind="query",action="execute",outcome="ok",duration_ms=1,slow=False,status=None,count=1,recorded=10))
        r=request_detail(db,1,"a"*32,lambda *a:True)
        assert r["request"]["route"]=="/orders/{id}" and len(r["events"])==1
        r=request_detail(db,1,"b"*32,lambda *a:True)
        assert r["request"] is None and len(r["events"])==1
        with pytest.raises(PermissionError):request_detail(db,1,"a"*32,lambda *a:False)
    finally:db.engine.dispose()
