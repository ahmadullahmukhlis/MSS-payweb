import argparse
import json
from unittest.mock import Mock
import pytest
from pyweb.cli_redis_queue import configure_redis_queue,run_redis_queue,read_dispatch_payload
from pyweb.redis_job_queue import RedisQueue

def parse(*args):
    parser=argparse.ArgumentParser()
    configure_redis_queue(parser.add_subparsers(dest="command",required=True))
    return parser.parse_args(args)

@pytest.fixture
def queue(monkeypatch):
    c=Mock()
    q=RedisQueue(c)
    q.register("mail",lambda *a:None)
    monkeypatch.setattr("pyweb.cli_redis_queue.select_redis_queue",lambda *a:q)
    return q

def test_default_dispatch_unchanged(queue,capsys):
    queue.client.eval.return_value=1
    assert run_redis_queue(None,parse("queue:redis-dispatch","mail"))==0
    assert set(json.loads(capsys.readouterr().out))=={"id"}

def test_idempotency_receipts(queue,capsys):
    queue.client.eval.side_effect=[1,2]
    args=parse("queue:redis-dispatch","mail","--idempotency-key","tenant:1")
    run_redis_queue(None,args)
    first=json.loads(capsys.readouterr().out)
    run_redis_queue(None,args)
    second=json.loads(capsys.readouterr().out)
    assert first["created"] and not second["created"] and first["id"]==second["id"]

def test_payload_file(tmp_path,queue,capsys):
    path=tmp_path/"payload.json";path.write_text('{"hello":"world"}')
    queue.client.eval.return_value=1
    assert run_redis_queue(None,parse("queue:redis-dispatch","mail","--payload-file",str(path)))==0
    assert json.loads(queue.client.eval.call_args.args[-3])=={"hello":"world"}

def test_mutually_exclusive_payload():
    with pytest.raises(SystemExit):parse("queue:redis-dispatch","mail","--payload","null","--payload-file","a")

def test_file_limits(tmp_path):
    p=tmp_path/"large";p.write_bytes(b"x"*1048577)
    with pytest.raises(ValueError):read_dispatch_payload(parse("queue:redis-dispatch","mail","--payload-file",str(p)))
    with pytest.raises(ValueError):read_dispatch_payload(parse("queue:redis-dispatch","mail","--payload-file",str(tmp_path)))

def test_symlink_rejected(tmp_path):
    p=tmp_path/"real";p.write_text("null")
    l=tmp_path/"link";l.symlink_to(p)
    with pytest.raises(ValueError):read_dispatch_payload(parse("queue:redis-dispatch","mail","--payload-file",str(l)))

def test_strict_json_file(tmp_path):
    p=tmp_path/"bad";p.write_text('{"a":1,"a":2}')
    with pytest.raises(ValueError,match="Invalid JSON"):read_dispatch_payload(parse("queue:redis-dispatch","mail","--payload-file",str(p)))

def test_metrics(queue,capsys):
    queue.client.eval.return_value=[1000,1,2,3,0,4,10,500]
    assert run_redis_queue(None,parse("queue:redis-metrics"))==0
    assert json.loads(capsys.readouterr().out)["delayed"]==2

def test_health_exit_codes(queue,capsys):
    queue.client.eval.return_value=[1000,1,2,3,1,4,11,500]
    assert run_redis_queue(None,parse("queue:redis-health"))==1
    assert not json.loads(capsys.readouterr().out)["healthy"]
    assert run_redis_queue(None,parse("queue:redis-health","--max-expired","1"))==0

def test_bad_health_threshold_no_read(queue):
    with pytest.raises(ValueError):run_redis_queue(None,parse("queue:redis-health","--max-due","-1"))
    queue.client.eval.assert_not_called()
