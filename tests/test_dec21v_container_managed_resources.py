import asyncio
from contextlib import contextmanager,asynccontextmanager
from pyweb.container import Container
from pyweb import container_managed_resources as r
def container():
    c=Container()
    @contextmanager
    def a(): yield 1
    @asynccontextmanager
    async def b(): yield 2
    c.bind("a",lambda c:a());c.bind("b",lambda c:b());return c
def test_scope():
    async def go():
        async with r.async_managed_scope(container(),["a","b"]) as v: assert v=={"a":1,"b":2}
    asyncio.run(go())
def test_single():
    async def go():
        async with r.async_resource_single(container(),"b") as v: assert v==2
    asyncio.run(go())
def test_alias():
    async def go():
        async with r.async_resource_aliases(container(),{"x":"b"}) as v: assert v=={"x":2}
    asyncio.run(go())
def test_call(): assert asyncio.run(r.async_resource_call(container(),["a"],lambda v:v["a"]))==1
def test_pipeline(): assert asyncio.run(r.async_resource_pipeline(container(),["a"],[lambda v:v["a"],lambda v:2]))==(1,2)
def test_groups():
    async def go():
        async with r.async_resource_groups(container(),{"g":["b"]}) as v: assert v=={"g":{"b":2}}
    asyncio.run(go())
def test_transform():
    async def go():
        async with r.async_resource_transform(container(),["a"],{"a":lambda v:v+1}) as v: assert v=={"a":2}
    asyncio.run(go())
def test_dependency():
    g=r.resource_dependency(container(),["a"])();assert next(g)=={"a":1};g.close()
def test_async_dependency():
    async def go():
        g=r.async_resource_dependency(container(),["b"])();assert await anext(g)=={"b":2};await g.aclose()
    asyncio.run(go())
def test_timeout(): assert asyncio.run(r.async_resource_with_timeout(container(),["a"],lambda v:1,seconds=1))==1
