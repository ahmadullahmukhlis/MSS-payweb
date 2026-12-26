import asyncio
from contextlib import asynccontextmanager
from types import SimpleNamespace
import pytest
from sqlalchemy.exc import DBAPIError
from pyweb.database_async_retry import AsyncTransactionRetry

class Failure(Exception):
    sqlstate="40001"

def failure():return DBAPIError("private",{},Failure())

class Factory:
    def __init__(self,*,commit_fail=False,close_fail=False):
        self.calls=0;self.commits=0;self.rollbacks=0
        self.commit_fail=commit_fail;self.close_fail=close_fail
    @asynccontextmanager
    async def __call__(self):
        self.calls+=1
        tx=SimpleNamespace(is_active=True)
        @asynccontextmanager
        async def begin():
            try:
                yield
                if self.commit_fail and self.calls==1:raise failure()
            except BaseException:
                self.rollbacks+=1;raise
            else:self.commits+=1
            finally:tx.is_active=False
        @asynccontextmanager
        async def nested():yield
        yield SimpleNamespace(begin=begin,begin_nested=nested,in_transaction=lambda:tx.is_active,get_transaction=lambda:tx,get_bind=lambda:SimpleNamespace(dialect=SimpleNamespace(name="postgresql")))
        if self.close_fail:raise failure()

def run(factory,callback,**options):
    return asyncio.run(AsyncTransactionRetry(base=0).run(factory,callback,dialect="postgresql",replay_safe=True,**options))

def test_cleanup_error_never_replays():
    f=Factory(close_fail=True)
    async def cb(s):return 1
    with pytest.raises(DBAPIError):run(f,cb)
    assert f.calls==f.commits==1

def test_commit_failure_retries():
    f=Factory(commit_fail=True)
    async def cb(s):return 1
    assert run(f,cb)==1
    assert (f.calls,f.commits,f.rollbacks)==(2,1,1)

def test_failed_attempt_hooks_discarded():
    f=Factory(commit_fail=True);seen=[]
    async def after(n):seen.append(n)
    async def cb(s,h):h.defer_call("key",after,f.calls);return 2
    assert run(f,cb,with_hooks=True)==2
    assert seen==[2]

def test_hook_after_commit():
    f=Factory()
    async def after():assert f.commits==1
    async def cb(s,h):h.defer("key",after)
    run(f,cb,with_hooks=True)

def test_hook_dbapi_error_does_not_retry():
    f=Factory()
    async def after():raise failure()
    async def cb(s,h):h.defer("key",after)
    with pytest.raises(ExceptionGroup):run(f,cb,with_hooks=True)
    assert f.calls==1

def test_hook_limit():
    f=Factory()
    async def after():pass
    async def cb(s,h):h.defer("a",after);h.defer("b",after)
    with pytest.raises(ValueError):run(f,cb,with_hooks=True,maximum_hooks=1)
    assert f.commits==0

def test_savepoint_discards():
    f=Factory();seen=[]
    async def after(n):seen.append(n)
    async def cb(s,h):
        h.defer_call("a",after,1)
        with pytest.raises(ValueError):
            async with h.savepoint():h.defer_call("b",after,2);raise ValueError()
    run(f,cb,with_hooks=True)
    assert seen==[1]

def test_deadline():
    f=Factory()
    async def cb(s):await asyncio.sleep(10)
    with pytest.raises(TimeoutError):run(f,cb,deadline=.01)
    assert f.commits==0

def test_invalid_deadline():
    f=Factory()
    async def cb(s):pass
    with pytest.raises(ValueError):run(f,cb,deadline=True)
    assert f.calls==0

def test_rollback_no_callbacks():
    f=Factory()
    async def after():pytest.fail("Unexpected callback")
    async def cb(s,h):h.defer("key",after);raise ValueError()
    with pytest.raises(ValueError):run(f,cb,with_hooks=True)
    assert f.rollbacks==1
