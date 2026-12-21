import asyncio
import pytest
from pyweb.retry_executor import Retrier,RetryExhausted
def no_sleep(delay): pass
def fail(attempt): raise ValueError('failed')
def test_with_attempts():
    assert Retrier().with_attempts(2).policy.attempts==2
def test_with_backoff():
    assert Retrier().with_backoff(2,3).delays()==(2,3)
def test_retry_on():
    with pytest.raises(ValueError):
        Retrier().retry_on(KeyError).run(fail,sleep=no_sleep)
def test_retry_result():
    assert Retrier().retry_result(lambda x:x<2).run(lambda n:n,sleep=no_sleep)==2
def test_notify():
    calls=[]
    assert Retrier().retry_result(lambda x:x<2).notify(lambda n,e,d:calls.append((n,d))).run(lambda n:n,sleep=no_sleep)==2
    assert calls==[(1,1)]
def test_delays():
    assert Retrier().delays()==(1,2)
def test_run():
    def callback(n):
        if n<2: raise ValueError('transient')
        return n
    assert Retrier().run(callback,sleep=no_sleep)==2
def test_run_async():
    async def callback(n): return n
    assert asyncio.run(Retrier().retry_result(lambda x:x<2).run_async(callback,sleep=no_sleep))==2
def test_run_or():
    assert Retrier().run_or(fail,42,sleep=no_sleep)==42
def test_run_or_async():
    assert asyncio.run(Retrier().run_or_async(fail,42,sleep=no_sleep))==42
def test_result_exhaustion():
    with pytest.raises(RetryExhausted): Retrier().with_attempts(2).retry_result(lambda x:True).run(lambda n:n,sleep=no_sleep)
