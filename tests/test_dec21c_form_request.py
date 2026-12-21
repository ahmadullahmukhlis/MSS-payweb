from fastapi import FastAPI,HTTPException,Depends
from fastapi.testclient import TestClient
from pyweb.form_request import FormRequest
import pytest

def form(): return FormRequest({'name':'required|string'},authorize=lambda u,r:u=='admin')
def test_authorize():
    with pytest.raises(HTTPException) as e: form().authorize('guest',None)
    assert e.value.status_code==403
def test_prepare():
    f=FormRequest({'name':'string'},authorize=lambda u,r:True,prepare=lambda d:{'name':d['name'].strip()})
    assert f.prepare({'name':' A '})=={'name':'A'}
def test_validate(): assert form().validate({'name':'A'})=={'name':'A'}
def test_validate_http():
    with pytest.raises(HTTPException) as e: form().validate_http({})
    assert e.value.status_code==422
def test_errors(): assert form().errors({})=={'name':['Field is required.']}
def test_passes(): assert form().passes({'name':'A'})
def test_fails(): assert form().fails({'name':1})
def client(user='admin',max_bytes=65536):
    f=FormRequest({'name':'required|string'},authorize=lambda u,r:u=='admin',max_bytes=max_bytes)
    app=FastAPI()
    @app.post('/items')
    async def store(data=Depends(f.dependency(lambda:user))): return data
    return TestClient(app)
def test_read():
    assert client().post('/items',content='{"name":"A","name":"B"}',headers={'Content-Type':'application/json'}).status_code==400
def test_resolve():
    assert client('guest').post('/items',json={'name':'A'}).status_code==403
def test_dependency():
    assert client().post('/items',json={'name':'A'}).json()=={'name':'A'}
def test_budget():
    assert client(max_bytes=4).post('/items',json={'name':'A'}).status_code==413
