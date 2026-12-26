import asyncio
from contextlib import asynccontextmanager
from types import SimpleNamespace
import pytest
from sqlalchemy.exc import DBAPIError
from pyweb.database_async_retry import AsyncTransactionRetry,TransactionDeadlineExceeded

class Failure(Exception):sqlstate="40001"
def failure():return DBAPIError("private",{},Failure())
async def swallow():
    try:await asyncio.sleep(10)
    except asyncio.CancelledError:pass
class Factory:
    def __init__(self,phase=None):self.calls=0;self.commits=0;self.phase=phase
    @asynccontextmanager
    async def __call__(self):
        self.calls+=1
        if self.phase=="admission":await swallow()
        tx=SimpleNamespace(is_active=True)
        @asynccontextmanager
        async def begin():
            try:
                yield
                if self.phase=="commit":await swallow()
                self.commits+=1
            finally:tx.is_active=False
        yield SimpleNamespace(begin=begin,in_transaction=lambda:tx.is_active,get_transaction=lambda:tx,get_bind=lambda:SimpleNamespace(dialect=SimpleNamespace(name="postgresql")))
        if self.phase=="cleanup":await swallow()

def run(f,cb,**kw):
    return asyncio.run(AsyncTransactionRetry(base=0).run(f,cb,dialect="postgresql",replay_safe=True,deadline=.02,**kw))

def test_swallowed_callback():
    f=Factory()
    async def cb(s):await swallow();return 1
    with pytest.raises(TransactionDeadlineExceeded) as e:run(f,cb)
    assert e.value.phase=="callback" and e.value.committed is False and f.commits==0

def test_admission():
    f=Factory("admission")
    async def cb(s):pytest.fail("expired callback")
    with pytest.raises(TransactionDeadlineExceeded):run(f,cb)
    assert f.commits==0

def test_commit():
    f=Factory("commit")
    async def cb(s):return 1
    with pytest.raises(TransactionDeadlineExceeded) as e:run(f,cb)
    assert e.value.committed is True and f.commits==1 and f.calls==1

def test_cleanup():
    f=Factory("cleanup")
    async def cb(s):return 1
    with pytest.raises(TransactionDeadlineExceeded) as e:run(f,cb)
    assert e.value.phase=="cleanup" and e.value.committed is True

def test_retry_wait():
    f=Factory()
    async def cb(s):raise failure()
    async def pause(v):await swallow()
    with pytest.raises(TransactionDeadlineExceeded) as e:run(f,cb,pause=pause)
    assert e.value.phase=="retry_wait" and f.calls==1

def test_observer():
    f=Factory()
    async def cb(s):raise failure()
    async def observer(v):await swallow()
    async def pause(v):pytest.fail("expired pause")
    with pytest.raises(TransactionDeadlineExceeded):run(f,cb,observe=observer,pause=pause)
    assert f.calls==1

def test_after_commit():
    f=Factory()
    async def after():await swallow()
    async def later():pytest.fail("expired hook")
    async def cb(s,h):h.defer("a",after);h.defer("b",later)
    with pytest.raises(TransactionDeadlineExceeded) as e:run(f,cb,with_hooks=True)
    assert e.value.phase=="after_commit" and e.value.committed is True and f.commits==1

def test_normal_timeout_not_reclassified():
    f=Factory()
    async def cb(s):raise TimeoutError("application")
    with pytest.raises(TimeoutError,match="application") as e:run(f,cb)
    assert not isinstance(e.value,TransactionDeadlineExceeded)

def test_normal_deadline():
    f=Factory()
    async def cb(s):await asyncio.sleep(10)
    with pytest.raises(TransactionDeadlineExceeded) as e:run(f,cb)
    assert e.value.committed is False and f.commits==0

def test_success():
    f=Factory()
    async def cb(s):return 5
    assert run(f,cb)==5 and f.commits==1
