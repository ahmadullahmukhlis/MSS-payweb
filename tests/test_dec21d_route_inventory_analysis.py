from pyweb.route_inventory import named_routes,route_paths,method_counts,route_exists,dynamic_paths,static_paths,route_methods,route_names,prefix_counts,route_diff

def test_named_routes():
    from fastapi import FastAPI
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    app.add_api_route('/items',lambda:[],methods=['GET'],name='index')
    app.add_api_route('/items/{id}',lambda id:id,methods=['GET'],name='show')
    assert named_routes(app,'index')[0][1]=='/items'

def test_route_paths():
    from fastapi import FastAPI
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    app.add_api_route('/items',lambda:[],methods=['GET'],name='index')
    app.add_api_route('/items/{id}',lambda id:id,methods=['GET'],name='show')
    assert route_paths(app)==('/items','/items/{id}')

def test_method_counts():
    from fastapi import FastAPI
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    app.add_api_route('/items',lambda:[],methods=['GET'],name='index')
    app.add_api_route('/items/{id}',lambda id:id,methods=['GET'],name='show')
    assert method_counts(app)=={'GET':2}

def test_route_exists():
    from fastapi import FastAPI
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    app.add_api_route('/items',lambda:[],methods=['GET'],name='index')
    app.add_api_route('/items/{id}',lambda id:id,methods=['GET'],name='show')
    assert route_exists(app,'/items')

def test_dynamic_paths():
    from fastapi import FastAPI
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    app.add_api_route('/items',lambda:[],methods=['GET'],name='index')
    app.add_api_route('/items/{id}',lambda id:id,methods=['GET'],name='show')
    assert dynamic_paths(app)==('/items/{id}',)

def test_static_paths():
    from fastapi import FastAPI
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    app.add_api_route('/items',lambda:[],methods=['GET'],name='index')
    app.add_api_route('/items/{id}',lambda id:id,methods=['GET'],name='show')
    assert static_paths(app)==('/items',)

def test_route_methods():
    from fastapi import FastAPI
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    app.add_api_route('/items',lambda:[],methods=['GET'],name='index')
    app.add_api_route('/items/{id}',lambda id:id,methods=['GET'],name='show')
    assert route_methods(app,'/items')==('GET',)

def test_route_names():
    from fastapi import FastAPI
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    app.add_api_route('/items',lambda:[],methods=['GET'],name='index')
    app.add_api_route('/items/{id}',lambda id:id,methods=['GET'],name='show')
    assert route_names(app)==('index','show')

def test_prefix_counts():
    from fastapi import FastAPI
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    app.add_api_route('/items',lambda:[],methods=['GET'],name='index')
    app.add_api_route('/items/{id}',lambda id:id,methods=['GET'],name='show')
    assert prefix_counts(app,['/items','/other'])=={'/items':2,'/other':0}

def test_route_diff():
    from fastapi import FastAPI
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    app.add_api_route('/items',lambda:[],methods=['GET'],name='index')
    app.add_api_route('/items/{id}',lambda id:id,methods=['GET'],name='show')
    assert route_diff(app,app)=={'added':(),'removed':()}
