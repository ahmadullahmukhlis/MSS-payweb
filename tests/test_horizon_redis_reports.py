from unittest.mock import Mock
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.redis_job_queue import RedisQueue
from pyweb.horizon_redis_reports import validate_metrics,evaluate_metrics,redis_fleet_report,redis_reports_router

METRICS={"timestamp_ms":10000,"due":2,"delayed":1,"active":3,"expired":1,"terminal":4,"total":11,"oldest_due_ms":800}

def make(name):
    q=RedisQueue(Mock(),name)
    q.metrics=Mock(return_value=dict(METRICS))
    q.status=Mock(return_value={"name":"mail","state":"pending","attempts":0,"maximum":3,"payload":"secret"})
    return q

def test_atomic_metrics_contract():
    q=RedisQueue(Mock())
    q.client.eval.return_value=[10000,2,1,3,1,4,11,800]
    assert q.metrics()==METRICS
    assert q.client.eval.call_args.args[-2:]==("metrics","")

def test_metrics_validation():
    with pytest.raises(ValueError):validate_metrics({**METRICS,"total":12})
    with pytest.raises(ValueError):validate_metrics({**METRICS,"expired":True})

def test_thresholds():
    r=evaluate_metrics(METRICS,max_due=1,max_due_ms=500)
    assert not r["healthy"] and r["exceeded"]==("expired","due","oldest_due_ms")

def test_fleet_totals():
    a,b=make("a"),make("b")
    r=redis_fleet_report({"a":a,"b":b},1,lambda *a:True,["b","a"])
    assert list(r["queues"])==["b","a"] and r["totals"]["total"]==22
    assert not r["healthy"]

def test_authorize_all_before_read():
    a,b=make("a"),make("b")
    with pytest.raises(PermissionError):
        redis_fleet_report({"a":a,"b":b},1,lambda u,action,name,id:name=="a",["a","b"])
    a.metrics.assert_not_called();b.metrics.assert_not_called()

def test_duplicate_storage():
    a=make("a")
    with pytest.raises(ValueError):redis_fleet_report({"a":a,"b":a},1,lambda *a:True,["a"])

def client(q,authorize=lambda *a:True):
    app=FastAPI()
    app.include_router(redis_reports_router({"a":q},lambda:1,authorize))
    return TestClient(app)

def test_fleet_private():
    r=client(make("a")).get("/horizon/redis/fleet?names=a")
    assert r.status_code==200 and r.headers["Cache-Control"]=="private, no-store"

def test_status_excludes_payload():
    r=client(make("a")).get("/horizon/redis/a/jobs/"+"a"*32)
    assert r.status_code==200 and "payload" not in r.json()

def test_denied_status_no_read():
    q=make("a")
    r=client(q,lambda *a:False).get("/horizon/redis/a/jobs/"+"a"*32)
    assert r.status_code==403
    q.status.assert_not_called()

def test_backend_failure_private():
    q=make("a");q.metrics.side_effect=RuntimeError("redis secret")
    r=client(q).get("/horizon/redis/fleet?names=a")
    assert r.status_code==503 and "redis secret" not in r.text
