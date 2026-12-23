import asyncio
import pytest
from contextlib import asynccontextmanager
from types import SimpleNamespace
from pyweb import provider_resource_graph as m
@asynccontextmanager
async def resource(app,deps):yield 'ready'

def test_resource_spec():
    assert m.resource_spec(resource,kind=str)['kind'] is str

def test_resource_graph():
    with pytest.raises(ValueError):m.resource_graph({'a':m.resource_spec(resource,depends=['b'])})

def test_resource_order():
    assert m.resource_order({'b':m.resource_spec(resource,depends=['a']),'a':m.resource_spec(resource)})==('a','b')

def test_resource_closure():
    assert set(m.resource_closure({'a':m.resource_spec(resource),'b':m.resource_spec(resource,depends=['a'])},['b']))=={'a','b'}

def test_resource_dependency_values():
    assert dict(m.resource_dependency_values(m.resource_spec(resource,depends=['a']),{'a':1,'b':2}))=={'a':1}

def test_resource_context():
    events=[]
    @asynccontextmanager
    async def first(app,deps):
        events.append('open a')
        try:yield 7
        finally:events.append('close a')
    @asynccontextmanager
    async def second(app,deps):
        events.append('open b')
        try:yield deps['a']+1
        finally:events.append('close b')
    async def check():
        async with m.resource_context({'b':m.resource_spec(second,depends=['a']),'a':m.resource_spec(first)})(None) as values:assert values['b']==8
    asyncio.run(check());assert events==['open a','open b','close b','close a']

def test_resource_state_lifespan():
    async def check():
        app=SimpleNamespace(state=SimpleNamespace())
        async with m.resource_state_lifespan({'a':m.resource_spec(resource)})(app):assert app.state.pyweb_resource_graph['a']=='ready'
        assert not hasattr(app.state,'pyweb_resource_graph')
    asyncio.run(check())

def test_resource_lookup():
    app=SimpleNamespace(state=SimpleNamespace(pyweb_resource_graph={'a':1}));assert m.resource_lookup(app,'a',kind=int)==1

def test_resource_dependency():
    from fastapi import FastAPI,Depends
    from fastapi.testclient import TestClient
    app=FastAPI(lifespan=m.resource_state_lifespan({'a':m.resource_spec(resource)}))
    @app.get('/')
    def index(value=Depends(m.resource_dependency('a'))):return {'value':value}
    with TestClient(app) as client:assert client.get('/').json()=={'value':'ready'}

def test_compose_resource_lifespan():
    @asynccontextmanager
    async def existing(app):yield {'old':1}
    async def check():
        app=SimpleNamespace(state=SimpleNamespace())
        async with m.compose_resource_lifespan({'a':m.resource_spec(resource)},existing)(app) as value:assert value=={'old':1}
    asyncio.run(check())
