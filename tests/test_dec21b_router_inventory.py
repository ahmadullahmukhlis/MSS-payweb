from pyweb.core import Router

def test_route_names():
    router = Router()
    router.get('/users', lambda: [], name='users.index')
    router.get('/users/{id}', lambda id: id, name='users.show')
    assert router.route_names() == ('users.index', 'users.show')

def test_route_paths():
    router = Router()
    router.get('/users', lambda: [], name='users.index')
    router.get('/users/{id}', lambda id: id, name='users.show')
    assert router.route_paths() == ('/users', '/users/{id}')

def test_route_count():
    router = Router()
    router.get('/users', lambda: [], name='users.index')
    router.get('/users/{id}', lambda id: id, name='users.show')
    assert router.route_count() == 2

def test_has_route():
    router = Router()
    router.get('/users', lambda: [], name='users.index')
    router.get('/users/{id}', lambda id: id, name='users.show')
    assert router.has_route('/users') == True

def test_routes_with_name_prefix():
    router = Router()
    router.get('/users', lambda: [], name='users.index')
    router.get('/users/{id}', lambda id: id, name='users.show')
    assert router.routes_with_name_prefix('users.') == tuple(router.route_catalog())

def test_route_method_counts():
    router = Router()
    router.get('/users', lambda: [], name='users.index')
    router.get('/users/{id}', lambda id: id, name='users.show')
    assert router.route_method_counts() == {'GET': 2}

def test_duplicate_route_endpoints():
    router = Router()
    router.get('/users', lambda: [], name='users.index')
    router.get('/users/{id}', lambda id: id, name='users.show')
    assert router.duplicate_route_endpoints() == ()

def test_dynamic_routes():
    router = Router()
    router.get('/users', lambda: [], name='users.index')
    router.get('/users/{id}', lambda id: id, name='users.show')
    assert router.dynamic_routes() == (router.route_catalog()[1],)

def test_static_routes():
    router = Router()
    router.get('/users', lambda: [], name='users.index')
    router.get('/users/{id}', lambda id: id, name='users.show')
    assert router.static_routes() == (router.route_catalog()[0],)

def test_named_path():
    router = Router()
    router.get('/users', lambda: [], name='users.index')
    router.get('/users/{id}', lambda id: id, name='users.show')
    assert router.named_path('users.show', id='7') == '/users/7'

