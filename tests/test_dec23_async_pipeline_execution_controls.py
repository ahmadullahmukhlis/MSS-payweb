import asyncio
import pytest
from pyweb.async_pipeline import AsyncPipeline


def test_control_middleware():
    async def run():
        p = AsyncPipeline()
        observed = []
        assert await p.validate(lambda x: x > 0).then_return(1) == 1
        with pytest.raises(ValueError):
            await p.validate(lambda x: False).then_return(1)
        assert await p.stop_if(lambda x: True, lambda x: 0).run(1, lambda x: x + 10) == 0
        assert await p.tap_result(observed.append).run(2, lambda x: x * 3) == 6
        assert observed == [6]
        def fail(value):
            raise RuntimeError("failure")
        with pytest.raises(RuntimeError):
            await p.on_error(lambda e: observed.append(str(e))).ensure(observed.append).run(2, fail)
        assert observed == [6, 2, "failure"]
        branch = p.branch(lambda x: x > 0, p.transform(lambda x: x + 1), p.transform(lambda x: x - 1))
        assert await branch.then_return(1) == 2
        assert await branch.then_return(-1) == -2
        async def plus(value, proceed):
            return await proceed(value + 1)
        async def double(value, proceed):
            return await proceed(value * 2)
        assert await p.append(plus).substitute(plus, double).then_return(3) == 6
        assert await p.append(plus).insert_at(0, double).then_return(3) == 7
    asyncio.run(run())


def test_bounded_execution():
    async def run():
        active = peak = 0
        async def work(value):
            nonlocal active, peak
            active += 1
            peak = max(peak, active)
            try:
                await asyncio.sleep(0)
                return value * 2
            finally:
                active -= 1
        p = AsyncPipeline()
        assert await p.run_concurrent(range(6), work, concurrency=2) == (0, 2, 4, 6, 8, 10)
        assert peak == 2
        assert await p.run_until(range(100), work, lambda x: x >= 4, maximum=3) == (0, 2, 4)
        with pytest.raises(ValueError):
            await p.run_concurrent(range(3), work, maximum=2)
        with pytest.raises(ValueError):
            await p.run_until(range(3), work, lambda x: False, maximum=2)
    asyncio.run(run())
