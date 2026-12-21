import pytest
from fastapi import FastAPI,Request
from fastapi.testclient import TestClient
from pyweb.form_urlencoded import FormData
def sample(): return FormData(b'a=1&a=2&b=hello+world&blank=')
def test_from_request():
    app=FastAPI()
    @app.post('/')
    async def endpoint(request:Request): return (await FormData.from_request(request)).multi()
    response=TestClient(app).post('/',content='x=1&x=2',headers={'Content-Type':'application/x-www-form-urlencoded'})
    assert response.json()=={'x':['1','2']}
def test_pairs(): assert sample().pairs()[0]==('a','1')
def test_keys(): assert sample().keys()==('a','b','blank')
def test_values(): assert sample().values('a')==('1','2')
def test_one():
    with pytest.raises(ValueError): sample().one('a')
    assert sample().one('b')=='hello world'
def test_require():
    with pytest.raises(ValueError): sample().require('blank')
def test_unique(): assert FormData(b'a=1&b=2').unique()=={'a':'1','b':'2'}
def test_multi(): assert sample().multi()['a']==['1','2']
def test_only(): assert sample().only('a')==(('a','1'),('a','2'))
def test_without(): assert sample().without('a')==(('b','hello world'),('blank',''))
def test_bad_encoding():
    with pytest.raises(ValueError): FormData(b'a=%ZZ')
