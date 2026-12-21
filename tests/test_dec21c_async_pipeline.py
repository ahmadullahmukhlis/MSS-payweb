import asyncio
import pytest
from pyweb.async_pipeline import AsyncPipeline

async def plus(value,next): return await next(value+1)
async def double(value,next): return await next(value*2)

def test_through():
    assert AsyncPipeline((plus,)).through(double).steps==(double,)
def test_append():
    assert AsyncPipeline((plus,)).append(double).steps==(plus,double)
def test_prepend():
    assert AsyncPipeline((plus,)).prepend(double).steps==(double,plus)
def test_without():
    assert AsyncPipeline((plus,double)).without(plus).steps==(double,)
def test_count():
    assert AsyncPipeline((plus,)).count()==1
def test_when():
    assert AsyncPipeline().when(True,plus).count()==1
def test_unless():
    assert AsyncPipeline().unless(True,plus).count()==0
def test_run():
    assert asyncio.run(AsyncPipeline((plus,double)).run(2,lambda x:x+1))==7
def test_then_return():
    assert asyncio.run(AsyncPipeline((plus,double)).then_return(2))==6
def test_run_finally():
    calls=[]
    def fail(value): raise ValueError('failure')
    with pytest.raises(ValueError):
        asyncio.run(AsyncPipeline().run_finally(1,fail,lambda:calls.append('done')))
    assert calls==['done']
def test_single_use():
    async def twice(value,next):
        await next(value)
        return await next(value)
    with pytest.raises(RuntimeError):
        asyncio.run(AsyncPipeline((twice,)).then_return(1))
