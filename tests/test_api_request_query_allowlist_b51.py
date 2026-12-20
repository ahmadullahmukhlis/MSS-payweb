import pytest
from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.api_request_query_allowlist import query_policy
def client(**kw):
    app=FastAPI()
    @app.get('/',dependencies=[Depends(query_policy(allowed=['a','b'],**kw))])
    def home():return {}
    return TestClient(app)

def test_allowed():
    assert client().get('/?a=1').status_code==200

def test_unknown():
    assert client().get('/?c=1').status_code==400

def test_duplicate():
    assert client().get('/?a=1&a=2').status_code==400

def test_repeatable():
    assert client(repeatable=['a']).get('/?a=1&a=2').status_code==200

def test_required():
    assert client(required=['a']).get('/').status_code==400

def test_required_present():
    assert client(required=['a']).get('/?a=').status_code==200

def test_item_cap():
    assert client(max_items=1).get('/?a=1&b=2').status_code==400

def test_value_cap():
    assert client(max_value_length=1).get('/?a=ab').status_code==400

def test_invalid_required():
    with pytest.raises(ValueError):query_policy(allowed=['a'],required=['b'])

def test_invalid_scalar():
    with pytest.raises(ValueError):query_policy(allowed='a')
