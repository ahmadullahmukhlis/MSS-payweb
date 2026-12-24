import argparse
from threading import Event
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from pyweb.cli_redis_queue import configure_redis_queue,run_worker,run_redis_queue

def parse(*args):
    parser=argparse.ArgumentParser()
    configure_redis_queue(parser.add_subparsers(dest="command",required=True))
    return parser.parse_args(args)

def test_parser_dispatch():
    a=parse("queue:redis-dispatch","mail","--delay","5","--queue","emails")
    assert (a.name,a.delay,a.queue)==("mail",5,"emails")

def test_parser_work_bounds():
    a=parse("queue:redis-work","--max-jobs","2","--stop-when-idle")
    assert a.max_jobs==2 and a.stop_when_idle

def test_worker_counts():
    q=Mock()
    q.work_once.side_effect=[{"outcome":"completed"},{"outcome":"failed"},{"outcome":"lease_lost"}]
    assert run_worker(q,Event(),max_jobs=3)=={"reason":"jobs","jobs":3,"completed":1,"failed":1,"lease_lost":1}

def test_idle_stop():
    q=Mock();q.work_once.return_value=None
    assert run_worker(q,Event(),stop_when_idle=True)["reason"]=="idle"

def test_signal_stop():
    q=Mock();stop=Event();stop.set()
    assert run_worker(q,stop)["reason"]=="signal"
    q.work_once.assert_not_called()

def test_deadline():
    q=Mock()
    assert run_worker(q,Event(),max_seconds=1,clock=iter([0,1]).__next__)["reason"]=="deadline"
    q.work_once.assert_not_called()

def test_invalid_policy():
    q=Mock()
    with pytest.raises(ValueError):run_worker(q,Event(),max_jobs=True)
    q.work_once.assert_not_called()

def test_destructive_confirmation(monkeypatch):
    q=Mock()
    monkeypatch.setattr("pyweb.cli_redis_queue.select_redis_queue",lambda *a:q)
    with pytest.raises(PermissionError):run_redis_queue(None,parse("queue:redis-purge"))
    q.purge.assert_not_called()

def test_status_exit_code(monkeypatch,capsys):
    q=Mock();q.status.return_value=None
    monkeypatch.setattr("pyweb.cli_redis_queue.select_redis_queue",lambda *a:q)
    assert run_redis_queue(None,parse("queue:redis-status","a"*32))==1
    assert capsys.readouterr().out.strip()=="null"

def test_strict_payload(monkeypatch):
    q=Mock()
    monkeypatch.setattr("pyweb.cli_redis_queue.select_redis_queue",lambda *a:q)
    with pytest.raises(ValueError):
        run_redis_queue(None,parse("queue:redis-dispatch","mail","--payload",'{"a":1,"a":2}'))
    q.dispatch.assert_not_called()
