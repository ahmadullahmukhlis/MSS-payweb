from pyweb import Application, Router
from pyweb.route_inventory import routes


def test_nested_routes_and_direct_routes():
    child = Router()
    @child.get('/health', name='health')
    def health(): return {'ok': True}
    parent = Router()
    parent.include_router(child, prefix='/v1')
    app = Application()
    app.include_router(parent, prefix='/api')
    @app.get('/private', include_in_schema=False)
    def private(): return {}
    @app.websocket('/ws')
    async def ws(socket): pass
    result = routes(app)
    assert any(path == '/api/v1/health' and 'GET' in methods.split(',') for methods,path,_ in result)
    assert any(path == '/private' for _,path,_ in result)
    assert any(path == '/ws' and methods == 'WS' for methods,path,_ in result)


def test_deferred_routes_without_path():
    class DeferredRouter:
        pass
    class App:
        routes = [DeferredRouter()]
        def openapi(self):
            return {'paths': {'/nested': {'get': {'operationId':'nested_get'}, 'parameters':[]}}}
    assert routes(App()) == [('GET','/nested','nested_get')]
