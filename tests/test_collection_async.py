import asyncio
import pytest
from pyweb.collection_async import collect_async


def run(coro):
    return asyncio.run(coro)


def test_order_and_concurrency():
    async def scenario():
        active = peak = 0
        async def work(value):
            nonlocal active, peak
            active += 1
            peak = max(peak, active)
            try:
                await asyncio.sleep(0.001 * (4 - value))
                return value * 2
            finally:
                active -= 1
        result = await collect_async(range(4)).map(work, concurrency=2).collect()
        assert result.all() == [0, 2, 4, 6]
        assert peak == 2 and active == 0
    run(scenario())


def test_async_source_filter_reject_and_chunk():
    async def scenario():
        async def source():
            for i in range(10):
                yield i
        async def even(n):
            return n % 2 == 0
        result = await collect_async(source()).filter(even, concurrency=3).reject(
            lambda n: n == 2).take(3).chunk(2).collect()
        assert result.all() == [(0, 4), (6,)]
    run(scenario())


def test_reduce_and_single_use():
    async def scenario():
        c = collect_async([1, 2, 3])
        assert await c.reduce(lambda total, n: total + n, 0) == 6
        with pytest.raises(RuntimeError):
            await c.collect()
    run(scenario())


def test_timeout_and_cancellation_cleanup():
    async def scenario():
        closed = []
        async def source():
            try:
                yield 1
                yield 2
            finally:
                closed.append(True)
        async def slow(n):
            await asyncio.sleep(1)
        with pytest.raises(TimeoutError):
            await collect_async(source()).map(slow, concurrency=2, timeout=.01).collect()
        assert closed == [True]
    run(scenario())


def test_failure_cancels_other_tasks():
    async def scenario():
        ended = []
        async def work(n):
            if n == 1:
                await asyncio.sleep(0)
                raise ValueError("failure")
            try:
                await asyncio.sleep(5)
            finally:
                ended.append(n)
        with pytest.raises(ValueError, match="failure"):
            await collect_async([1,2]).map(work, concurrency=2).collect()
        assert ended == [2]
    run(scenario())


def test_budget_and_strict_predicate():
    async def scenario():
        with pytest.raises(ValueError):
            await collect_async(range(4)).collect(maximum=3)
        with pytest.raises(TypeError):
            await collect_async([1]).filter(lambda n: 1).collect()
        assert (await collect_async(range(4)).take(0).collect()).all() == []
    run(scenario())
