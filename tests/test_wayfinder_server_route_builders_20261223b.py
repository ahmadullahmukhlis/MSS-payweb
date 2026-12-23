from fastapi import FastAPI
import pytest
from pyweb import wayfinder as w
@pytest.fixture
def a():
    app=FastAPI()
    @app.get('/users/{id}',name='users.show')
    def show(id:int):return id
    return app

def test_route_parameters(a):
    assert w.route_parameters('/users/{id}')==('id',)

def test_encode_parameter(a):
    assert w.encode_parameter('a b')=='a%20b'

def test_route_manifest(a):
    assert w.route_manifest(a,names=['users.show'])['users.show']['parameters']==('id',)

def test_build_path(a):
    assert w.build_path('/users/{id}',{'id':4})=='/users/4'

def test_build_route(a):
    assert w.build_route(a,'users.show',{'id':2})=={'url':'/users/2','method':'GET'}

def test_manifest_digest(a):
    assert len(w.manifest_digest(a,names=['users.show']))==64

def test_manifest_by_method(a):
    assert 'users.show' in w.manifest_by_method(a,'GET',names=['users.show'])

def test_manifest_diff(a):
    assert w.manifest_diff({},w.route_manifest(a,names=['users.show']))['added']==('users.show',)

def test_generate_bounded(a):
    with pytest.raises(ValueError):w.generate_bounded(a,names=['users.show'],maximum=1)

def test_generate_digest(a):
    assert len(w.generate_digest(a,names=['users.show']))==64
