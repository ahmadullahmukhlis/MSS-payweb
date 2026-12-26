from threading import Event
from unittest.mock import Mock
import pytest
from pyweb.redis_job_queue import RedisQueue,RedisJob
from pyweb.redis_queue_renewed_worker import work_once_renewed

def setup():
    q=RedisQueue(Mock(),lease_seconds=2)
    job=RedisJob("a"*32,"mail",{"x":1},1,"b"*64)
    q.claim=Mock(return_value=job)
    q.renew=Mock(return_value=True)
    q.acknowledge=Mock(return_value=True)
    q.fail=Mock(return_value=True)
    q.register("mail",Mock())
    return q,job

def test_empty_queue():
    q,job=setup();q.claim.return_value=None
    assert work_once_renewed(q) is None
    q.renew.assert_not_called()

def test_success():
    q,job=setup()
    assert work_once_renewed(q)["outcome"]=="completed"
    q.acknowledge.assert_called_once_with(job)

def test_retry_on_handler_error():
    q,job=setup();q.handlers["mail"].side_effect=RuntimeError("private")
    assert work_once_renewed(q,retry_delay=7)["outcome"]=="failed"
    q.fail.assert_called_once_with(job,delay=7)

def test_renew_during_handler():
    q,job=setup();renewed=Event()
    def renew(j):renewed.set();return True
    q.renew.side_effect=renew
    q.register("mail",lambda *a:renewed.wait(2))
    result=work_once_renewed(q,interval=.01)
    assert result["renewals"]>=1 and result["outcome"]=="completed"

def test_ownership_loss():
    q,job=setup();renewed=Event()
    def renew(j):renewed.set();return False
    q.renew.side_effect=renew
    q.register("mail",lambda *a:renewed.wait(2))
    assert work_once_renewed(q,interval=.01)["reason"]=="ownership_lost"
    q.acknowledge.assert_not_called();q.fail.assert_not_called()

def test_renew_unknown():
    q,job=setup();renewed=Event()
    def renew(j):renewed.set();raise RuntimeError("private")
    q.renew.side_effect=renew
    q.register("mail",lambda *a:renewed.wait(2))
    assert work_once_renewed(q,interval=.01)["reason"]=="renewal_unknown"
    q.acknowledge.assert_not_called()

def test_finalization_unknown():
    q,job=setup();q.acknowledge.side_effect=RuntimeError("private")
    assert work_once_renewed(q)["reason"]=="finalization_unknown"

def test_finalization_not_owned():
    q,job=setup();q.acknowledge.return_value=False
    assert work_once_renewed(q)["reason"]=="ownership_lost"

def test_invalid_policy_no_claim():
    q,job=setup()
    for options in ({"interval":True},{"interval":1},{"max_renew_seconds":0},{"retry_delay":-1}):
        with pytest.raises(ValueError):work_once_renewed(q,**options)
    q.claim.assert_not_called()

def test_recovery_limit_forwarded():
    q,job=setup();work_once_renewed(q,recovery_limit=5)
    q.claim.assert_called_once_with(recovery_limit=5)
