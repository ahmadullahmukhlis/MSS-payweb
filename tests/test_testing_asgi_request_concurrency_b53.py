import pytest
import asyncio
from itertools import repeat
from fastapi import FastAPI
from pyweb.testing_asgi_request_concurrency import concurrent_requests
def run(app,paths,**kw):return asyncio.run(concurrent_requests(app,paths,**kw))
def setup():
    app=FastAPI()
    @app.get('/{i}')
    async def route(i:int):await asyncio.sleep(0);return i
    return app

def test_ordered():
    assert [r.json() for r in run(setup(),['/3','/1','/2'])]==[3,1,2]

def test_generator():
    assert [r.json() for r in run(setup(),('/'+str(i) for i in range(3)))]==[0,1,2]

def test_limit():
    app=FastAPI();active=peak=0
    @app.get('/')
    async def endpoint():
        nonlocal active,peak
        active+=1;peak=max(peak,active);await asyncio.sleep(.001);active-=1;return {}
    run(app,['/']*5,limit=2);assert peak==2

def test_deadline():
    app=FastAPI()
    @app.get('/')
    async def slow():await asyncio.sleep(1)
    with pytest.raises(TimeoutError):run(app,['/'],timeout=.01)

def test_error_response():
    app=FastAPI()
    @app.get('/')
    def fail():raise RuntimeError()
    assert run(app,['/'],raise_app_exceptions=False)[0].status_code==500

def test_invalid_limit():
    with pytest.raises(ValueError):run(setup(),['/1'],limit=True)

def test_invalid_timeout():
    with pytest.raises(ValueError):run(setup(),['/1'],timeout=float('nan'))

def test_scalar():
    with pytest.raises(ValueError):run(setup(),'/1')

def test_unbounded():
    with pytest.raises(ValueError):run(setup(),repeat('/1'))

def test_external():
    with pytest.raises(ValueError):run(setup(),['//evil.test'])
