from threading import Event
from unittest.mock import Mock
import pytest
from pyweb.redis_job_queue import RedisQueue
from pyweb.redis_queue_weighted_worker import weighted_cycle,run_weighted_worker

def queues():
    result={n:RedisQueue(Mock(),n) for n in ("a","b")}
    for q in result.values():q.work_once=Mock(return_value={"outcome":"completed"})
    return result

def test_interleaved_cycle():
    assert weighted_cycle(queues(),{"a":3,"b":1})==("a","b","a","a")

def test_weighted_counts():
    q=queues()
    result=run_weighted_worker(q,{"a":3,"b":1},Event(),max_jobs=8)
    assert result["queues"]["a"]["completed"]==6 and result["queues"]["b"]["completed"]==2
    assert result["reason"]=="jobs"

def test_empty_queue_does_not_starve_other():
    q=queues();q["a"].work_once.return_value=None
    result=run_weighted_worker(q,{"a":3,"b":1},Event(),max_jobs=4)
    assert result["queues"]["b"]["completed"]==4

def test_all_idle():
    q=queues()
    for x in q.values():x.work_once.return_value=None
    result=run_weighted_worker(q,{"a":3,"b":1},Event(),stop_when_idle=True)
    assert result["reason"]=="idle" and result["jobs"]==0
    assert all(x.work_once.call_count==1 for x in q.values())

def test_stop_signal():
    q=queues();stop=Event();stop.set()
    assert run_weighted_worker(q,{"a":1,"b":1},stop)["reason"]=="signal"
    assert all(x.work_once.call_count==0 for x in q.values())

def test_deadline():
    q=queues()
    assert run_weighted_worker(q,{"a":1,"b":1},Event(),max_seconds=1,clock=iter([0,1]).__next__)["reason"]=="deadline"

def test_outcome_counts_and_retry_delay():
    q=queues();q["a"].work_once.return_value={"outcome":"failed"};q["b"].work_once.return_value={"outcome":"lease_lost"}
    r=run_weighted_worker(q,{"a":1,"b":1},Event(),max_jobs=2,retry_delay=3)
    assert r["totals"]=={"completed":0,"failed":1,"lease_lost":1}
    q["a"].work_once.assert_called_once_with(retry_delay=3)

def test_duplicate_storage():
    q=queues()
    with pytest.raises(ValueError):weighted_cycle({"a":q["a"],"b":q["a"]},{"a":1,"b":1})

def test_invalid_bounds():
    q=queues()
    for weights in ({"a":True,"b":1},{"a":0,"b":1},{"a":1}):
        with pytest.raises(ValueError):weighted_cycle(q,weights)
    with pytest.raises(ValueError):run_weighted_worker(q,{"a":1,"b":1},Event(),max_jobs=True)
    assert all(x.work_once.call_count==0 for x in q.values())

def test_invalid_worker_result():
    q=queues();q["a"].work_once.return_value={"outcome":"unknown"}
    with pytest.raises(RuntimeError):run_weighted_worker(q,{"a":1,"b":1},Event(),max_jobs=1)
