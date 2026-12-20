import pytest
from itertools import repeat
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.http_trusted_host_guard import install_host_guard
def client(hosts):
    app=FastAPI();install_host_guard(app,hosts)
    @app.get('/')
    def home():return {'ok':True}
    return TestClient(app)

def test_exact():
    assert client(['example.test']).get('/',headers={'host':'example.test'}).status_code==200

def test_deny():
    assert client(['example.test']).get('/',headers={'host':'evil.test'}).status_code==400

def test_wildcard():
    assert client(['*.example.test']).get('/',headers={'host':'a.example.test'}).status_code==200

def test_wildcard_apex():
    assert client(['*.example.test']).get('/',headers={'host':'example.test'}).status_code==400

def test_normalize():
    assert client(['EXAMPLE.TEST']).get('/',headers={'host':'example.test'}).status_code==200

def test_wildcard_all():
    with pytest.raises(ValueError):client(['*'])

def test_wildcard_middle():
    with pytest.raises(ValueError):client(['a.*.test'])

def test_empty_label():
    with pytest.raises(ValueError):client(['a..test'])

def test_host_port():
    with pytest.raises(ValueError):client(['example.test:80'])

def test_infinite_inventory():
    with pytest.raises(ValueError):client(repeat('example.test'))
