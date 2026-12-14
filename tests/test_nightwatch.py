from pyweb import Database
from pyweb.request_diagnostics import RequestEntry
from pyweb.nightwatch import Policy,evaluate

def test_alerts_bound_window_and_sample_floor():
    db=Database("sqlite://")
    RequestEntry.__table__.create(db.engine)
    try:
        with db.transaction() as s:
            for i,stamp,status,duration in [(1,999,200,50),(2,998,503,1500),(3,1,503,5000)]:
                s.add(RequestEntry(request_id=f"{i:032x}",route="/orders",method="GET",status=status,duration_ms=duration,queries=0,incomplete=False,recorded=stamp))
        result=evaluate(db,minutes=1,now=1000,policy=Policy(minimum=2))
        assert result["samples"]==2 and result["error_basis_points"]==5000
        assert result["alerts"]==["error-rate","slow-rate"]
        assert evaluate(db,minutes=1,now=1000)["alerts"]==[]
    finally:db.engine.dispose()
