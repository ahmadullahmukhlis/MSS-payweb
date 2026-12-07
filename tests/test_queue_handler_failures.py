from pyweb.queue_handler_failures import RetryPolicy,RetryableHandler
import pytest

def test_retry():
    calls=[]
    def handler(payload):
        calls.append(payload)
        if len(calls)<2: raise OSError()
        return payload
    class Context:
        def heartbeat(self): return True
    assert RetryableHandler(handler,sleep=lambda _:None)("x",Context())=="x"
    assert calls==["x","x"]

def test_cap():
    assert RetryPolicy(10,1,3).delay(8)==3

def test_lost_lease():
    def fail(payload): raise OSError()
    class Context:
        def heartbeat(self): return False
    with pytest.raises(RuntimeError): RetryableHandler(fail,sleep=lambda _:None)(1,Context())
