import asyncio
import pytest
from pyweb.collection_async import collect_async

def run(coro):return asyncio.run(coro)
def values(collection):return run(collection.collect()).all()

def test_map_indexed():
    async def fn(i,v):await asyncio.sleep(0);return (i,v*2)
    assert values(collect_async([2,3]).map_indexed(fn,concurrency=2))==[(0,4),(1,6)]

def test_filter_indexed():
    async def fn(i,v):return i%2==0
    assert values(collect_async([1,2,3,4]).filter_indexed(fn,concurrency=2))==[1,3]
    with pytest.raises(TypeError):values(collect_async([1]).filter_indexed(lambda *a:1))

def test_nth():
    assert values(collect_async(range(10)).nth(3,2))==[2,5,8]
    assert values(collect_async([1]).nth(3,2))==[]
    with pytest.raises(ValueError):collect_async([]).nth(0)

def test_intersperse():
    assert values(collect_async([1,2,3]).intersperse(None))==[1,None,2,None,3]
    assert values(collect_async([]).intersperse(0))==[]

def test_take_until():
    async def main():
        closed=[]
        async def source():
            try:
                for i in range(100):yield i
            finally:closed.append(True)
        assert (await collect_async(source()).take_until(lambda v:v==3).collect()).all()==[0,1,2]
        assert closed==[True]
    run(main())

def test_skip_until():
    assert values(collect_async([1,2,3,1]).skip_until(lambda v:v==3))==[3,1]

def test_contains_strict():
    assert not run(collect_async([True,1.0]).contains_strict(1))
    assert run(collect_async([True,1]).contains_strict(1))

def test_count_where_budget():
    assert run(collect_async([1,2,3]).count_where(lambda v:v%2==1))==2
    with pytest.raises(ValueError):run(collect_async([1,2]).count_where(lambda v:False,maximum=1))

def test_search():
    assert run(collect_async(["a","b","c"]).search(lambda v:v=="b"))==1
    assert run(collect_async([]).search(lambda v:True,default=-1))==-1

def test_ensure():
    assert values(collect_async([1,"a"]).ensure(int,str))==[1,"a"]
    with pytest.raises(TypeError):values(collect_async([1,"a"]).ensure(int))
    with pytest.raises(TypeError):collect_async([]).ensure()
