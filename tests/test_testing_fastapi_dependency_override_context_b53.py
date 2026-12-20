import pytest
from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.testing_fastapi_dependency_override_context import dependency_overrides as override
def a():return 'a'
def b():return 'b'
def c():return 'c'
def setup():
    app=FastAPI()
    @app.get('/')
    def endpoint(value=Depends(a)):return value
    return app

def test_request():
    app=setup()
    with override(app,{a:b}):assert TestClient(app).get('/').json()=='b'
    assert TestClient(app).get('/').json()=='a'

def test_prior():
    app=setup();app.dependency_overrides[a]=c
    with override(app,{a:b}):assert app.dependency_overrides[a] is b
    assert app.dependency_overrides[a] is c

def test_nested():
    app=setup()
    with override(app,{a:b}):
        with override(app,{a:c}):assert app.dependency_overrides[a] is c
        assert app.dependency_overrides[a] is b
    assert not app.dependency_overrides

def test_exception():
    app=setup()
    with pytest.raises(RuntimeError):
        with override(app,{a:b}):raise RuntimeError()
    assert not app.dependency_overrides

def test_unrelated():
    app=setup()
    with override(app,{a:b}):app.dependency_overrides[c]=b
    assert app.dependency_overrides=={c:b}

def test_full_restore():
    app=setup();app.dependency_overrides[c]=a
    with override(app,{a:b},restore_all=True):app.dependency_overrides.clear();app.dependency_overrides[b]=c
    assert app.dependency_overrides=={c:a}

def test_invalid_app():
    with pytest.raises(TypeError):
        with override(None,{}):pass

def test_invalid_mapping():
    with pytest.raises(ValueError):
        with override(setup(),[]):pass

def test_invalid_callable():
    with pytest.raises(TypeError):
        with override(setup(),{a:1}):pass

def test_invalid_policy():
    with pytest.raises(ValueError):
        with override(setup(),{},restore_all=1):pass
