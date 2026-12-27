import asyncio
import pytest
from pyweb.http_handler_deadline import *
def test_no_scope():
    async def run():
        with pytest.raises(RuntimeError):deadline_budget()
    asyncio.run(run())
def test_factory():
    async def run():
        async def value():return 42
        assert await run_deadline_factory(value,seconds=1)==42
    asyncio.run(run())
def test_sleep():
    async def run():
        with pytest.raises(HandlerDeadlineExceeded):await run_with_deadline(deadline_sleep(2),1)
    asyncio.run(run())
def test_report():
    async def run():
        assert not deadline_report()["active"]
        async def inner():assert deadline_report()["active"]
        await run_with_deadline(inner(),1)
    asyncio.run(run())
def test_required():
    async def run():
        async def inner():
            with pytest.raises(HandlerDeadlineExceeded):deadline_require_budget(2)
        await run_with_deadline(inner(),1)
    asyncio.run(run())
