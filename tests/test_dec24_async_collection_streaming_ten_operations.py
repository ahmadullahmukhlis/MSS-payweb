import asyncio
import pytest
from pyweb.collection_async import collect_async

def test_streaming_transformations():
    async def run():
        seen=[]
        async def add(total,n):return total+n
        rows=collect_async(range(6)).skip(2).tap_each(seen.append).scan(add,0).enumerate(5)
        assert seen==[]
        assert (await rows.take(2).collect()).all()==[(5,2),(6,5)]
        assert seen==[2,3]
    asyncio.run(run())

def test_distinct_key_budget_and_order():
    async def run():
        async def key(v):return v[0]
        assert (await collect_async(["aa","ab","ba"]).distinct(key).collect()).all()==["aa","ba"]
        with pytest.raises(ValueError):await collect_async([1,2]).distinct(maximum_keys=1).collect()
    asyncio.run(run())

def test_while_operations_and_short_circuit_cleanup():
    async def run():
        closed=[]
        async def source():
            try:
                for i in range(5):yield i
            finally:closed.append(True)
        assert (await collect_async(source()).take_while(lambda v:v<2).collect()).all()==[0,1]
        assert closed==[True]
        seen=[]
        def test(v):
            seen.append(v)
            return v<2
        assert (await collect_async(range(5)).skip_while(test).collect()).all()==[2,3,4]
        assert seen==[0,1,2]
    asyncio.run(run())

def test_terminal_operations():
    async def run():
        assert await collect_async([1,2,3]).first(lambda v:v>1)==2
        assert await collect_async([]).first(default="none")=="none"
        assert await collect_async([None]).any(lambda v:True)
        assert not await collect_async([1,2]).all(lambda v:v<2)
        assert await collect_async([]).all(lambda v:False)
        with pytest.raises(ValueError):await collect_async(range(5)).any(lambda v:False,maximum=2)
        with pytest.raises(TypeError):await collect_async([1]).first(lambda v:1)
    asyncio.run(run())

def test_deadline_cannot_be_suppressed():
    async def run():
        async def work(v):
            try:await asyncio.sleep(1)
            except asyncio.CancelledError:return v
        with pytest.raises(TimeoutError):
            await collect_async([1]).map(work,timeout=.001).collect()
    asyncio.run(run())
