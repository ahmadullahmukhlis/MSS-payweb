import asyncio
import pytest
from pyweb.concurrency import Concurrency, TaskFailures

def test_task_deadline():
    async def slow():
        await asyncio.sleep(1)
    async def fast():
        return 42
    with pytest.raises(TaskFailures) as exc:
        asyncio.run(Concurrency.run_async({"slow":slow,"fast":fast}, timeout=0.01))
    assert isinstance(exc.value.errors["slow"], TimeoutError)
    assert exc.value.results == {"fast":42}
