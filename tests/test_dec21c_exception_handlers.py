import asyncio
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.exception_handlers import ExceptionHandlers
from pyweb.structured_errors import Problem
def registry(): return ExceptionHandlers().register_problem(LookupError,Problem(404,'Not found'))
def test_register(): assert ExceptionHandlers().register(ValueError,lambda r,e:Problem(400,'Bad request')).has(ValueError)
def test_register_if_missing(): assert not registry().register_if_missing(LookupError,lambda r,e:None)
def test_register_problem(): assert registry().has(LookupError)
def test_has(): assert not registry().has(KeyError)
def test_kinds(): assert registry().kinds()==(LookupError,)
def test_forget():
    r=registry();assert r.forget(LookupError) and not r.has(LookupError)
def test_clear():
    r=registry();assert r.clear()==1 and r.kinds()==()
def test_resolve(): assert callable(registry().resolve(KeyError('private')))
def test_render():
    response=asyncio.run(registry().render(None,KeyError('private')))
    assert response.status_code==404 and b'private' not in response.body
def test_install():
    app=FastAPI()
    registry().install(app)
    @app.get('/')
    def endpoint(): raise KeyError('private')
    response=TestClient(app).get('/')
    assert response.status_code==404 and response.headers['cache-control']=='no-store'
