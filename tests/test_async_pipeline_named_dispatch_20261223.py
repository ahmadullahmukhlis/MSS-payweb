import asyncio
import pytest
from pyweb.async_pipeline import AsyncPipeline
async def step(v,next): return await next(v+1)
@pytest.fixture
def p(): return AsyncPipeline((step,))

def test_contains(p):
    assert p.contains(step)

def test_slice(p):
    assert p.slice(0,0).count()==0

def test_reverse(p):
    assert p.append(step).reverse().count()==2

def test_unique(p):
    assert p.append(step).unique().count()==1

def test_remove_at(p):
    assert p.remove_at(0).count()==0

def test_replace_at(p):
    assert p.replace_at(0,step).steps==(step,)

def test_run_named(p):
    assert asyncio.run(p.run_named({"a":1},lambda v:v*2))=={"a":4}

def test_run_named_concurrent(p):
    assert asyncio.run(p.run_named_concurrent({"a":1,"b":2},lambda v:v))=={"a":2,"b":3}

def test_run_reduce(p):
    assert asyncio.run(p.run_reduce([1,2],lambda v:v,lambda a,b:a+b,0))==5

def test_map_destination(p):
    assert asyncio.run(p.map_destination(lambda v:v*2)(1,lambda v:v))==4
