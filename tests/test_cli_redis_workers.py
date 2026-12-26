import argparse,json
from types import SimpleNamespace
from threading import Event
from unittest.mock import Mock
import pytest
from pyweb.cli_redis_queue import configure_redis_queue,run_redis_queue
from pyweb.cli_redis_workers import parse_weights,weighted_command,worker_processor
from pyweb.redis_job_queue import RedisQueue


def parse(*args):
    p=argparse.ArgumentParser()
    configure_redis_queue(p.add_subparsers(dest="command",required=True))
    return p.parse_args(args)


def registry():
    qs={n:RedisQueue(Mock(),n,lease_seconds=2) for n in ("a","b")}
    for q in qs.values():q.work_once=Mock(return_value={"outcome":"completed"})
    return SimpleNamespace(redis_queues=qs),qs


def test_parse_weights():
    assert parse_weights(["a=3","b=1"])=={"a":3,"b":1}

@pytest.mark.parametrize("values",[["a=1","a=2"],["a=0"],["a=101"],["a=1.2"],["a=１"],["a"]])
def test_invalid_weights(values):
    with pytest.raises(ValueError):parse_weights(values)

def test_weighted_worker():
    app,qs=registry()
    args=parse("queue:redis-weighted-work","--weight","a=3","--weight","b=1","--max-jobs","4")
    result=weighted_command(app,args,Event())
    assert result["queues"]["a"]["completed"]==3 and result["queues"]["b"]["completed"]==1

def test_unknown_queue_preflight():
    app,qs=registry()
    with pytest.raises(ValueError):
        weighted_command(app,parse("queue:redis-weighted-work","--weight","a=1","--weight","missing=1"),Event())
    qs["a"].work_once.assert_not_called()

def test_renew_requires_flag():
    app,qs=registry()
    with pytest.raises(ValueError):worker_processor(qs["a"],parse("queue:redis-once","--renew-interval",".1"))

def test_renewed_once(monkeypatch,capsys):
    app,qs=registry()
    renewal=Mock(return_value={"outcome":"completed","renewals":1})
    monkeypatch.setattr("pyweb.cli_redis_workers.work_once_renewed",renewal)
    assert run_redis_queue(app,parse("queue:redis-once","--queue","a","--renew","--renew-interval",".1"))==0
    assert json.loads(capsys.readouterr().out)["renewals"]==1
    renewal.assert_called_once_with(qs["a"],interval=.1,max_renew_seconds=3600,retry_delay=0)
    qs["a"].work_once.assert_not_called()

def test_default_once_unchanged(capsys):
    app,qs=registry()
    assert run_redis_queue(app,parse("queue:redis-once","--queue","a"))==0
    qs["a"].work_once.assert_called_once_with(retry_delay=0)

def test_renewal_preflight_all_queues():
    app,qs=registry()
    qs["b"].lease_ms=1000
    with pytest.raises(ValueError):
        weighted_command(app,parse("queue:redis-weighted-work","--weight","a=1","--weight","b=1","--renew","--renew-interval",".75"),Event())
    qs["a"].work_once.assert_not_called()
