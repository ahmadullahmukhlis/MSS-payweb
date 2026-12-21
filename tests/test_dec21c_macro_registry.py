import asyncio
import pytest
from pyweb.macro_registry import Macros
def registry(): return Macros().register('double',lambda n:n*2)
def test_register(): assert registry().call('double',3)==6
def test_register_if():
    m=registry();assert not m.register_if('double',lambda n:0)
def test_register_many(): assert Macros().register_many({'a':lambda:1,'b':lambda:2}).names()==('a','b')
def test_has(): assert registry().has('double')
def test_names(): assert registry().names()==('double',)
def test_forget():
    m=registry();assert m.forget('double') and not m.has('double')
def test_clear():
    m=registry();assert m.clear()==1 and m.names()==()
def test_resolve(): assert callable(registry().resolve('double'))
def test_call(): assert registry().call('double',4)==8
def test_call_async():
    async def cb(n): return n+1
    assert asyncio.run(Macros().register('a',cb).call_async('a',3))==4
