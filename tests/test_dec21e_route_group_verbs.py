from pyweb.route_group import RouteGroup

def test_get():
    from fastapi import APIRouter
    g=RouteGroup().prefix('/api').named('api')
    r=APIRouter()
    def handler(): return {'ok': True}
    assert g.get(r,'/items',handler,name='items') and r.routes[-1].path=='/api/items' and 'GET' in r.routes[-1].methods

def test_post():
    from fastapi import APIRouter
    g=RouteGroup().prefix('/api').named('api')
    r=APIRouter()
    def handler(): return {'ok': True}
    assert g.post(r,'/items',handler,name='items') and r.routes[-1].path=='/api/items' and 'POST' in r.routes[-1].methods

def test_put():
    from fastapi import APIRouter
    g=RouteGroup().prefix('/api').named('api')
    r=APIRouter()
    def handler(): return {'ok': True}
    assert g.put(r,'/items',handler,name='items') and r.routes[-1].path=='/api/items' and 'PUT' in r.routes[-1].methods

def test_patch():
    from fastapi import APIRouter
    g=RouteGroup().prefix('/api').named('api')
    r=APIRouter()
    def handler(): return {'ok': True}
    assert g.patch(r,'/items',handler,name='items') and r.routes[-1].path=='/api/items' and 'PATCH' in r.routes[-1].methods

def test_delete():
    from fastapi import APIRouter
    g=RouteGroup().prefix('/api').named('api')
    r=APIRouter()
    def handler(): return {'ok': True}
    assert g.delete(r,'/items',handler,name='items') and r.routes[-1].path=='/api/items' and 'DELETE' in r.routes[-1].methods

def test_head():
    from fastapi import APIRouter
    g=RouteGroup().prefix('/api').named('api')
    r=APIRouter()
    def handler(): return {'ok': True}
    assert g.head(r,'/items',handler,name='items') and r.routes[-1].path=='/api/items' and 'HEAD' in r.routes[-1].methods

def test_options():
    from fastapi import APIRouter
    g=RouteGroup().prefix('/api').named('api')
    r=APIRouter()
    def handler(): return {'ok': True}
    assert g.options(r,'/items',handler,name='items') and r.routes[-1].path=='/api/items' and 'OPTIONS' in r.routes[-1].methods

def test_route():
    from fastapi import APIRouter
    g=RouteGroup().prefix('/api').named('api')
    r=APIRouter()
    def handler(): return {'ok': True}
    assert g.route(r,['GET'],'/items',name='items')(handler) is handler and r.routes[-1].name=='api.items'

def test_without_tags():
    from fastapi import APIRouter
    g=RouteGroup().prefix('/api').named('api')
    r=APIRouter()
    def handler(): return {'ok': True}
    assert g.tagged('test').without_tags().tags==()

def test_without_dependencies():
    from fastapi import APIRouter
    g=RouteGroup().prefix('/api').named('api')
    r=APIRouter()
    def handler(): return {'ok': True}
    assert g.without_dependencies().dependencies==()
