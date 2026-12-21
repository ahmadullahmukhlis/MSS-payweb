import asyncio
import pytest
from pyweb.middleware_registry import MiddlewareRegistry
def wrap(app):
    async def middleware(scope,receive,send):
        scope['order'].append('middleware')
        await app(scope,receive,send)
    return middleware
def registry(): return MiddlewareRegistry().register('auth',wrap)
def test_register(): assert registry().has('auth')
def test_has(): assert not registry().has('missing')
def test_names(): assert registry().names()==('auth',)
def test_group(): assert registry().group('web',['auth']).has('web')
def test_groups(): assert registry().group('web',['auth']).groups()=={'web':('auth',)}
def test_expand(): assert registry().group('web',['auth']).expand(['web','auth'])==('auth','auth')
def test_forget():
    r=registry();assert r.forget('auth')
def test_factory(): assert registry().factory('auth') is wrap
def test_compose():
    async def app(scope,receive,send): scope['order'].append('app')
    scope={'order':[]}
    asyncio.run(registry().compose(app,['auth'])(scope,None,None))
    assert scope['order']==['middleware','app']
def test_catalog(): assert registry().catalog()=={'middleware':('auth',),'groups':{}}
