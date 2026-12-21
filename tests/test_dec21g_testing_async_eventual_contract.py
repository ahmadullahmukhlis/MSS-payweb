import asyncio

async def value(v):
    return v

from pyweb.testing_eventual_assertions import assert_eventually_equal_async, assert_eventually_contains_async, assert_eventually_count_async, assert_eventually_greater_async, eventually_all_async, poll_samples_async, assert_stable_async, assert_monotonic_async, assert_eventually_missing_async, assert_eventually_predicate_async

def test_assert_eventually_equal_async():
    async def run():
        assert await assert_eventually_equal_async(lambda: value(2),2)==2
    asyncio.run(run())


def test_assert_eventually_contains_async():
    async def run():
        assert await assert_eventually_contains_async(lambda:value([1]),1)==[1]
    asyncio.run(run())


def test_assert_eventually_count_async():
    async def run():
        assert await assert_eventually_count_async(lambda:value([1]),1)==1
    asyncio.run(run())


def test_assert_eventually_greater_async():
    async def run():
        assert await assert_eventually_greater_async(lambda:value(3),2)==3
    asyncio.run(run())


def test_eventually_all_async():
    async def run():
        assert await eventually_all_async([lambda:value(1),lambda:value(2)])==(1,2)
    asyncio.run(run())


def test_poll_samples_async():
    async def run():
        assert await poll_samples_async(lambda:value(1),2,interval=0)==(1,1)
    asyncio.run(run())


def test_assert_stable_async():
    async def run():
        assert await assert_stable_async(lambda:value(1),1,2,interval=0)==(1,1)
    asyncio.run(run())


def test_assert_monotonic_async():
    async def run():
        assert await assert_monotonic_async(lambda:value(1),2,interval=0)==(1,1)
    asyncio.run(run())


def test_assert_eventually_missing_async():
    async def run():
        assert await assert_eventually_missing_async(lambda:value([1]),2)==[1]
    asyncio.run(run())


def test_assert_eventually_predicate_async():
    async def run():
        assert await assert_eventually_predicate_async(lambda:value(2),lambda x:x==2)==2
    asyncio.run(run())
