import pytest
from pyweb import Database
from pyweb.request_diagnostics import RequestEntry
from pyweb.pulse_histogram import latency_histogram
def test_histogram_counts_disjoint_buckets_and_excludes_incomplete_rows():
    db=Database("sqlite://");RequestEntry.__table__.create(db.engine)
    try:
        with db.transaction() as s:
            for i,(route,duration,incomplete) in enumerate([("/orders",100,False),("/orders",101,False),("/orders",300,False),("/orders",400,True),("/private",500,False)]):
                s.add(RequestEntry(request_id=f"{i:032x}",route=route,method="GET",status=200,duration_ms=duration,queries=0,incomplete=incomplete,recorded=100))
        report=latency_histogram(db,1,"/orders",lambda u,r:r=="/orders",bounds=[100,250],now=100)
        assert report["samples"]==3
        assert [b["requests"] for b in report["buckets"]]==[1,1,1]
        with pytest.raises(PermissionError):latency_histogram(db,1,"/private",lambda *a:False,now=100)
        with pytest.raises(ValueError):latency_histogram(db,1,"/orders",lambda *a:True,bounds=[250,100])
    finally:db.engine.dispose()
