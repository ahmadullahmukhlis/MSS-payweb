from unittest.mock import Mock
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.redis_job_queue import RedisQueue
from pyweb.horizon_redis_dashboard import redis_dashboard_router

ROOT="/horizon/redis/dashboard"
def setup(policy=lambda *a:True,user=1):
    a,b=[RedisQueue(Mock(),name) for name in ("mail","private")]
    a.metrics=Mock(return_value={"timestamp_ms":1000,"due":2,"delayed":1,"active":0,
        "expired":0,"terminal":3,"total":6,"oldest_due_ms":500})
    b.metrics=Mock(return_value={"timestamp_ms":1001,"due":0,"delayed":0,"active":0,
        "expired":0,"terminal":4,"total":4,"oldest_due_ms":0})
    app=FastAPI();app.include_router(redis_dashboard_router({"mail":a,"private":b},lambda:user,policy))
    return TestClient(app),a,b

def test_dashboard_counts():
    c,a,b=setup()
    r=c.get(ROOT)
    assert r.status_code==200 and "Fleet status: Healthy" in r.text
    assert "<td>10</td>" in r.text and "Independent snapshots" in r.text

def test_accessible_table():
    c,a,b=setup()
    html=c.get(ROOT).text
    assert '<caption>Redis job inventory and health</caption>' in html
    assert 'scope="row"' in html and 'scope="col"' in html and '<legend>Queues</legend>' in html

def test_private_headers():
    c,a,b=setup()
    r=c.get(ROOT)
    assert r.headers["Cache-Control"]=="private, no-store"
    assert "frame-ancestors 'none'" in r.headers["Content-Security-Policy"]
    assert r.headers["Referrer-Policy"]=="no-referrer"

def test_hidden_queue():
    c,a,b=setup(lambda user,action,name,id:name=="mail")
    r=c.get(ROOT)
    assert r.status_code==200 and "private" not in r.text
    b.metrics.assert_not_called()

def test_selection():
    c,a,b=setup()
    assert c.get(ROOT+"?names=mail").status_code==200
    a.metrics.assert_called_once();b.metrics.assert_not_called()

def test_unavailable_selection_no_reads():
    c,a,b=setup(lambda user,action,name,id:name=="mail")
    assert c.get(ROOT+"?names=mail&names=private").status_code==403
    a.metrics.assert_not_called();b.metrics.assert_not_called()

def test_no_actor():
    c,a,b=setup(user=None)
    assert c.get(ROOT).status_code==403
    a.metrics.assert_not_called()

def test_duplicate_selection():
    c,a,b=setup()
    assert c.get(ROOT+"?names=mail&names=mail").status_code==422
    a.metrics.assert_not_called()

def test_health_thresholds():
    c,a,b=setup()
    r=c.get(ROOT+"?max_due=1")
    assert "Fleet status: Threshold exceeded" in r.text

def test_private_failure():
    c,a,b=setup();a.metrics.side_effect=RuntimeError("redis credential")
    r=c.get(ROOT)
    assert r.status_code==503 and "redis credential" not in r.text
