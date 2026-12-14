import pytest
from pyweb import Database
from pyweb.request_diagnostics import RequestEntry
from pyweb.telescope_query_budget import query_budget
def test_budget_filters_route_window_and_incomplete_requests():
    db=Database("sqlite://");RequestEntry.__table__.create(db.engine)
    try:
        with db.transaction() as s:
            for i,(route,stamp,count,partial) in enumerate([("/orders",100,10,False),("/orders",100,30,False),("/orders",100,99,True),("/private",100,99,False),("/orders",20,99,False)]):
                s.add(RequestEntry(request_id=f"{i:032x}",route=route,method="GET",status=200,duration_ms=1,queries=count,incomplete=partial,recorded=stamp))
        assert query_budget(db,1,"/orders",lambda *a:True,minutes=1,now=100)=={"requests":2,"queries":40,"maximum":30,"over_budget":1,"average":20.0}
        with pytest.raises(PermissionError):query_budget(db,1,"/private",lambda *a:False)
    finally:db.engine.dispose()
