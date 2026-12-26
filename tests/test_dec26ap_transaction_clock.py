import asyncio
import time
import pytest
from pyweb.database_async_retry import AsyncTransactionRetry,TransactionDeadlineExceeded
from test_dec26ad_async_retry_deadline import Factory,failure,swallow

def run(factory,callback,**options):
    return asyncio.run(AsyncTransactionRetry(base=0).run(factory,callback,dialect="postgresql",replay_safe=True,deadline=.01,**options))

def test_cpu_callback():
    f=Factory()
    async def cb(s):time.sleep(.03);return 1
    with pytest.raises(TransactionDeadlineExceeded) as e:run(f,cb)
    assert e.value.phase=="callback" and e.value.committed is False and f.commits==0

def test_cpu_callback_error():
    f=Factory()
    async def cb(s):time.sleep(.03);raise ValueError("private")
    with pytest.raises(TransactionDeadlineExceeded) as e:run(f,cb)
    assert e.value.committed is False

def test_cpu_observer():
    f=Factory()
    async def cb(s):raise failure()
    def observe(event):time.sleep(.03)
    async def pause(v):pytest.fail("late pause")
    with pytest.raises(TransactionDeadlineExceeded):run(f,cb,observe=observe,pause=pause)
    assert f.calls==1

def test_cpu_hook():
    f=Factory()
    async def first():time.sleep(.03)
    async def second():pytest.fail("late hook")
    async def cb(s,h):h.defer("first",first);h.defer("second",second)
    with pytest.raises(TransactionDeadlineExceeded) as e:run(f,cb,with_hooks=True)
    assert e.value.committed is True and f.commits==1

def authorized(f,cb,allow,**options):
    return asyncio.run(AsyncTransactionRetry().authorized(f,cb,actor="u",authorize=allow,dialect="postgresql",replay_safe=True,**options))

def test_authorization_suppression():
    f=Factory()
    async def allow(a):await swallow();return True
    async def cb(s):pytest.fail("late callback")
    with pytest.raises(TransactionDeadlineExceeded) as e:authorized(f,cb,allow,deadline=.01)
    assert e.value.phase=="authorization" and f.calls==0

def test_cpu_authorization():
    f=Factory()
    def allow(a):time.sleep(.03);return True
    async def cb(s):pytest.fail("late callback")
    with pytest.raises(TransactionDeadlineExceeded):authorized(f,cb,allow,authorization_timeout=.01)
    assert f.calls==0

def test_invalid_authorization_timeout():
    f=Factory()
    async def cb(s):return 1
    with pytest.raises(ValueError):authorized(f,cb,lambda a:pytest.fail("invalid budget"),authorization_timeout=True)

def test_invalid_shared_deadline():
    f=Factory()
    async def cb(s):return 1
    with pytest.raises(ValueError):authorized(f,cb,lambda a:pytest.fail("invalid budget"),deadline=0)

def test_shared_deadline():
    f=Factory()
    async def allow(a):await asyncio.sleep(.05);return True
    async def cb(s):await asyncio.sleep(.1);return 1
    with pytest.raises(TransactionDeadlineExceeded):authorized(f,cb,allow,deadline=.12)
    assert f.commits==0

def test_unlimited_run():
    f=Factory()
    async def cb(s):return 1
    assert authorized(f,cb,lambda a:True)==1 and f.commits==1
