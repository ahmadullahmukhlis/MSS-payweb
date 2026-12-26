import asyncio
import pytest
from pyweb.collection_async import collect_async

async def items(collection):return list(await collection.collect())

def run(coro):return asyncio.run(coro)

def test_concat():assert run(items(collect_async([1,2]).concat([3])))==[1,2,3]
def test_zip():
    assert run(items(collect_async([1,2]).zip(["a"])))==[(1,"a")]
    with pytest.raises(ValueError):run(items(collect_async([1,2]).zip(["a"],strict=True)))
def test_zip_longest():assert run(items(collect_async([1]).zip_longest(["a","b"])))==[(1,"a"),(None,"b")]
def test_interleave():assert run(items(collect_async([1,2,3]).interleave(["a"])))==[1,"a",2,3]
def test_chunk_while():
    assert run(items(collect_async([1,2,4,5]).chunk_while(lambda a,b:b==a+1)))==[(1,2),(4,5)]
    with pytest.raises(ValueError):run(items(collect_async([1,2]).chunk_while(lambda a,b:True,maximum_chunk=1)))
def test_take_last():assert run(items(collect_async([1,2,3]).take_last(2)))==[2,3]
def test_skip_last():assert run(items(collect_async([1,2,3]).skip_last(2)))==[1]
def test_pad():assert run(items(collect_async([1]).pad(3,0)))==[1,0,0]
def test_combine():
    assert run(collect_async(["a","b"]).combine([1,2]))=={"a":1,"b":2}
    with pytest.raises(ValueError):run(collect_async(["a","a"]).combine([1,2]))
def test_join():
    assert run(collect_async(["a","é"]).join("-"))=="a-é"
    with pytest.raises(ValueError):run(collect_async(["a","é"]).join("-",max_bytes=3))
