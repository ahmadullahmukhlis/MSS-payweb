import asyncio
import pytest
from types import SimpleNamespace
from pyweb.database_async_commit_hooks import AsyncCommitHooks

def test_authorized_registration_is_atomic():
    async def run():
        hooks=AsyncCommitHooks(SimpleNamespace(in_transaction=lambda:True),maximum=2)
        async def callback():return 1
        rows=[["a",callback],["b",callback]]
        async def deny(actor,key):return key=="a"
        with pytest.raises(PermissionError):await hooks.register_authorized(rows,actor="owner",authorize=deny)
        assert hooks.pending()==()
        async def allow(actor,key):
            rows[1][0]="unapproved"
            return True
        assert await hooks.register_authorized(rows,actor="owner",authorize=allow)==("a","b")
        assert hooks.pending()==("a","b")
    asyncio.run(run())
