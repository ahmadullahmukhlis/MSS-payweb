import asyncio
from contextlib import asynccontextmanager
from types import SimpleNamespace
import pytest
from pyweb.database_async_commit_hooks import async_commit_transaction,run_async_commit_transaction,run_authorized_async_commit_transaction

class Factory:
    def __init__(self):self.committed=False;self.rollback=False;self.opened=0
    @asynccontextmanager
    async def __call__(self):
        self.opened+=1
        tx=SimpleNamespace(is_active=True)
        @asynccontextmanager
        async def begin():
            try:yield
            except BaseException:self.rollback=True;raise
            else:self.committed=True
            finally:tx.is_active=False
        @asynccontextmanager
        async def nested():yield
        yield SimpleNamespace(begin=begin,begin_nested=nested,in_transaction=lambda:tx.is_active,get_transaction=lambda:tx)

def test_after_commit():
    async def main():
        f=Factory();calls=[]
        async def callback():assert f.committed;calls.append("done")
        async with async_commit_transaction(f) as (_,hooks):
            hooks.defer("a",callback)
            assert calls==[]
        assert calls==["done"]
    asyncio.run(main())

def test_rollback_discards():
    async def main():
        f=Factory()
        async def callback():pytest.fail("Rolled-back callback")
        with pytest.raises(ValueError):
            async with async_commit_transaction(f) as (_,h):
                h.defer("a",callback);raise ValueError
        assert f.rollback
    asyncio.run(main())

def test_duplicate_atomic_inventory():
    async def main():
        async def cb():pass
        async with async_commit_transaction(Factory()) as (_,h):
            with pytest.raises(ValueError):h.register_many([("a",cb),("a",cb)])
            assert h.pending()==()
    asyncio.run(main())

def test_budget_and_cancel():
    async def main():
        async def cb():pass
        async with async_commit_transaction(Factory(),maximum=1) as (_,h):
            h.defer("a",cb)
            assert h.remaining()==0
            with pytest.raises(ValueError):h.defer("b",cb)
            assert h.cancel("a")
            assert h.remaining()==1
    asyncio.run(main())

def test_defer_call():
    async def main():
        calls=[]
        async def cb(value):calls.append(value)
        async with async_commit_transaction(Factory()) as (_,h):h.defer_call("a",cb,3)
        assert calls==[3]
    asyncio.run(main())

def test_savepoint_rollback():
    async def main():
        calls=[]
        async def cb(value):calls.append(value)
        async with async_commit_transaction(Factory()) as (_,h):
            h.defer_call("a",cb,1)
            with pytest.raises(ValueError):
                async with h.savepoint():
                    h.cancel("a");h.defer_call("b",cb,2);raise ValueError
            assert h.pending()==("a",)
        assert calls==[1]
    asyncio.run(main())

def test_savepoint_success():
    async def main():
        calls=[]
        async def cb():calls.append(1)
        async with async_commit_transaction(Factory()) as (_,h):
            async with h.savepoint():h.defer("a",cb)
        assert calls==[1]
    asyncio.run(main())

def test_task_isolation():
    async def main():
        async def cb():pass
        async with async_commit_transaction(Factory()) as (_,h):
            async def other():h.defer("a",cb)
            with pytest.raises(RuntimeError):await asyncio.create_task(other())
    asyncio.run(main())

def test_post_commit_failure_does_not_skip_later():
    async def main():
        f=Factory();calls=[]
        async def fail():raise ValueError
        async def cb():calls.append(1)
        with pytest.raises(ExceptionGroup):
            async with async_commit_transaction(f) as (_,h):
                h.defer("a",fail);h.defer("b",cb)
        assert f.committed and calls==[1]
    asyncio.run(main())

def test_runner_and_authorization():
    async def main():
        f=Factory()
        async def op(s,h):return 7
        with pytest.raises(PermissionError):
            await run_authorized_async_commit_transaction(f,op,actor="u",authorize=lambda a:False)
        assert f.opened==0
        assert await run_async_commit_transaction(f,op)==7
    asyncio.run(main())
