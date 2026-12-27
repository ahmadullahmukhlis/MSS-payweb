from pyweb.horizon_reports_api import reports_router
from pyweb.queue import Queue
def test_observation_queries():
    q=object.__new__(Queue)
    router=reports_router(q,lambda:None,lambda *a:False)
    for route in router.routes:
        if route.path.endswith(("/fleet/history","/admission","/{worker}","/expired-leases","/due-age")):
            assert any(p.name=="now" for p in route.dependant.query_params)
