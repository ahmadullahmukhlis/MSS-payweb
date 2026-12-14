import asyncio
from contextvars import ContextVar
import pytest
from pyweb.octane_tasks import concurrent
from pyweb.concurrency import TaskFailures
def test_timeout_and_context_isolation():
    async def run():
        marker=ContextVar("marker",default=None);marker.set("request-secret")
        finalized=[]
        async def quick():return marker.get()
        async def slow():
            try:await asyncio.sleep(10)
            finally:finalized.append(True)
        with pytest.raises(TaskFailures) as exc:await concurrent({"quick":quick,"slow":slow},timeout=.03)
        assert exc.value.results=={"quick":None}
        assert isinstance(exc.value.errors["slow"],TimeoutError)
        assert finalized==[True]
        assert await concurrent({"one":quick})=={"one":None}
    asyncio.run(run())
