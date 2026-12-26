import asyncio
from contextlib import asynccontextmanager
from types import SimpleNamespace
import pytest
from pyweb.database_async_commit_hooks import async_commit_transaction,PostCommitCleanupError
from test_dec26n_async_commit_hooks import Factory

def run(c):return asyncio.run(c)

class CleanupFactory(Factory):
    @asynccontextmanager
    async def __call__(self):
        async with super().__call__() as session:yield session
        raise OSError("private cleanup")

class CommitFailure:
    @asynccontextmanager
    async def __call__(self):
        tx=SimpleNamespace(is_active=True)
        @asynccontextmanager
        async def begin():
            yield
            tx.is_active=False
            raise OSError("private commit")
        yield SimpleNamespace(begin=begin,in_transaction=lambda:tx.is_active,get_transaction=lambda:tx)

async def noop():pass

def test_committed_cleanup_failure():
    async def main():
        f=CleanupFactory()
        with pytest.raises(PostCommitCleanupError) as e:
            async with async_commit_transaction(f) as (_,h):h.defer("a",lambda:pytest.fail("callback after cleanup failure"))
        assert f.committed and e.value.committed is True and e.value.phase=="cleanup"
        assert h.status()=={"state":"cleanup-failed","committed":True,"callbacks":{"a":"skipped"}}
    run(main())

def test_unknown_commit():
    async def main():
        with pytest.raises(OSError):
            async with async_commit_transaction(CommitFailure()) as (_,h):h.defer("a",lambda:pytest.fail("unknown commit"))
        assert h.status()=={"state":"commit-unknown","committed":None,"callbacks":{"a":"skipped"}}
    run(main())

def test_rollback():
    async def main():
        f=Factory()
        with pytest.raises(ValueError):
            async with async_commit_transaction(f) as (_,h):
                h.defer("a",noop)
                raise ValueError()
        assert f.rollback and h.status()["committed"] is False and h.status()["state"]=="discarded"
    run(main())

def test_success():
    async def main():
        async with async_commit_transaction(Factory()) as (_,h):h.defer("a",noop)
        assert h.status()=={"state":"committed","committed":True,"callbacks":{"a":"completed"}}
    run(main())

def test_callback_failure():
    async def main():
        async def bad():raise ValueError("private")
        with pytest.raises(ExceptionGroup):
            async with async_commit_transaction(Factory()) as (_,h):h.defer("a",bad);h.defer("b",noop)
        assert h.status()=={"state":"callback-failed","committed":True,"callbacks":{"a":"failed","b":"completed"}}
    run(main())

def test_callback_cancelled():
    async def main():
        async def cancel():raise asyncio.CancelledError()
        with pytest.raises(asyncio.CancelledError):
            async with async_commit_transaction(Factory()) as (_,h):h.defer("a",cancel);h.defer("b",noop)
        assert h.status()=={"state":"callback-interrupted","committed":True,"callbacks":{"a":"interrupted","b":"skipped"}}
    run(main())

def test_status_isolated():
    async def main():
        async with async_commit_transaction(Factory()) as (_,h):h.defer("a",noop)
        h.status()["callbacks"].clear()
        assert h.status()["callbacks"]=={"a":"completed"}
    run(main())

def test_cleanup_cancelled():
    class Cancel(Factory):
        @asynccontextmanager
        async def __call__(self):
            async with super().__call__() as s:yield s
            raise asyncio.CancelledError()
    async def main():
        with pytest.raises(asyncio.CancelledError):
            async with async_commit_transaction(Cancel()) as (_,h):h.defer("a",noop)
        assert h.status()["committed"] is True and h.status()["callbacks"]=={"a":"skipped"}
    run(main())

def test_manual_transaction_end():
    async def main():
        with pytest.raises(RuntimeError):
            async with async_commit_transaction(Factory()) as (s,h):s.get_transaction().is_active=False
        assert h.status()["committed"] is None
    run(main())

def test_invalid_factory():
    async def main():
        with pytest.raises(TypeError):
            async with async_commit_transaction(None):pass
    run(main())
