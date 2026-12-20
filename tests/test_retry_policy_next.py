from pyweb.retry_policy import *

def test_behavior():
    p=RetryPolicy(5,2,5)
    assert p.delay(1)==2
    assert p.delay(3)==5
    assert p.can_retry(4)
    assert not p.can_retry(5)
    assert p.schedule()==(2,4,5,5)
