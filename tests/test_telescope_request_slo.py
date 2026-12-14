from pyweb import Database
from pyweb.request_diagnostics import RequestEntry
from pyweb.telescope_slo import request_slo
import pytest

def test_slo_counts_overlapping_failures_once():
    db=Database("sqlite://")
    RequestEntry.__table__.create(db.engine)
    try:
        with db.transaction() as s:
            for i,(route,status,duration,incomplete,stamp) in enumerate([
                ("/orders",200,100,False,1000),("/orders",500,900,True,1000),
                ("/orders",200,800,False,1000),("/other",500,800,False,1000),
                ("/orders",500,800,False,1)]):
                s.add(RequestEntry(request_id=f"{i:032x}",route=route,method="GET",status=status,
                    duration_ms=duration,queries=0,incomplete=incomplete,recorded=stamp))
        result=request_slo(db,route="/orders",minutes=1,now=1000,latency_ms=500,target_basis_points=9000)
        assert (result["samples"],result["good"],result["bad"],result["met"])==(3,1,2,False)
        assert request_slo(db,route="/none",now=1000)["met"] is None
        with pytest.raises(ValueError): request_slo(db,route="/orders",minutes=0)
    finally: db.engine.dispose()
