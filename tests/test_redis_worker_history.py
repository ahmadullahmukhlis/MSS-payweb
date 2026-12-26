from unittest.mock import Mock
import pytest
from pyweb.redis_job_queue import RedisQueue
from pyweb.redis_worker_history import RedisWorkerHistory,observed_processor

def setup():
    c=Mock();c.eval.return_value=1
    q=RedisQueue(c);q.work_once=Mock(return_value={"outcome":"completed"})
    return c,q

def test_record_key_and_arguments():
    c,q=setup();h=RedisWorkerHistory(q)
    h.record("completed",20)
    assert c.eval.call_args.args[1:]==(1,h.key,"record","completed",20)
    assert h.key.startswith(q.keys[0].removesuffix(":records"))

def test_report():
    c,q=setup();c.eval.return_value=[100,2,2,1,0,1,200]
    result=RedisWorkerHistory(q).report(minutes=5)
    assert result["attempts"]==4 and result["average_runtime_ms"]==50 and result["attempts_per_minute"]==.8

def test_empty_history():
    c,q=setup();c.eval.return_value=[100,0,0,0,0,0,0]
    assert RedisWorkerHistory(q).report()["average_runtime_ms"] is None

def test_invalid_admission():
    c,q=setup();h=RedisWorkerHistory(q)
    for args in (("bad",1),("failed",True),("completed",-1)):
        with pytest.raises(ValueError):h.record(*args)
    with pytest.raises(ValueError):h.report(minutes=1441)
    c.eval.assert_not_called()

def test_invalid_report():
    c,q=setup();c.eval.return_value=[100,0,1,0,0,0,100]
    with pytest.raises(RuntimeError):RedisWorkerHistory(q).report()

def test_worker_recording():
    c,q=setup();clock=iter([0,5000000]).__next__
    assert observed_processor(q,clock=clock)(retry_delay=3)["outcome"]=="completed"
    assert c.eval.call_args.args[-2:]==("completed",5)
    q.work_once.assert_called_once_with(retry_delay=3)

def test_idle_not_recorded():
    c,q=setup();q.work_once.return_value=None
    assert observed_processor(q)(retry_delay=0) is None
    c.eval.assert_not_called()

def test_unknown_outcome_preserved():
    c,q=setup();q.work_once.side_effect=RuntimeError("processor error")
    with pytest.raises(RuntimeError,match="processor error"):observed_processor(q)(retry_delay=0)
    assert c.eval.call_args.args[-2]=="unknown"

def test_history_failure_does_not_change_job_outcome():
    c,q=setup();c.eval.side_effect=RuntimeError("private")
    assert observed_processor(q)(retry_delay=0)=={"outcome":"completed"}

def test_live_redis_history():
    import os,uuid
    url=os.getenv("PYWEB_TEST_REDIS_URL")
    if not url:pytest.skip("Redis integration URL required")
    redis=pytest.importorskip("redis");c=redis.Redis.from_url(url)
    q=RedisQueue(c,namespace="test-"+uuid.uuid4().hex)
    h=RedisWorkerHistory(q)
    try:
        h.record("completed",10);h.record("failed",30)
        result=h.report(minutes=2)
        assert result["attempts"]==2 and result["average_runtime_ms"]==20
        assert c.ttl(h.key)>0
    finally:c.delete(h.key);c.close()
