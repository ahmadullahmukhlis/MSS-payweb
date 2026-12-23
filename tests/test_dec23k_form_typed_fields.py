import pytest
from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.form_typed_fields import *
def test_name():
    assert form_field_name("user.name")=="user.name"
    with pytest.raises(ValueError):form_field_name("bad name")
def test_field_spec():
    with pytest.raises(ValueError):form_field_spec(Field(required=True,default=3))
def test_schema():
    assert set(form_schema({"id":Field(int)}))=={"id"}
def test_scalar():
    assert form_scalar(FormData(b"id=2"),"id",Field(int))==2
    with pytest.raises(ValueError):form_scalar(FormData(b"id=1&id=2"),"id",Field(int))
def test_repeated():
    assert form_repeated(FormData(b"tag=a&tag=b"),"tag",Field(multiple=True))==["a","b"]
def test_typed_result():
    fields={"id":Field(int),"note":Field(required=False),"tags":Field(multiple=True,required=False,default=[])}
    assert form_typed_result(FormData(b"id=2"),fields)=={"id":2,"tags":[]}
    with pytest.raises(ValueError):form_typed_result(FormData(b"id=2&extra=1"),fields)
def test_limits():
    with pytest.raises(ValueError):form_typed_limits(seconds=0)
def test_read():
    app=FastAPI()
    @app.post("/")
    async def read(request:Request):return (await form_typed_read(request)).unique()
    assert TestClient(app).post("/",data={"name":"a"}).json()=={"name":"a"}
def test_resolve():
    app=FastAPI()
    @app.post("/")
    async def read(request:Request):return await form_typed_resolve(request,None,{"id":Field(int)},lambda *a:True)
    assert TestClient(app).post("/",json={}).status_code==403
def test_dependency():
    app=FastAPI()
    dep=form_typed_dependency(lambda:"user",lambda *a:True,{"id":Field(int),"tags":Field(multiple=True,required=False,default=[])})
    @app.post("/")
    def read(values=Depends(dep)):return values
    client=TestClient(app)
    assert client.post("/",data={"id":"3"}).json()=={"id":3,"tags":[]}
    assert client.post("/",data={"id":"x"}).status_code==422
    assert client.post("/",content="id=1&id=2",headers={"Content-Type":"application/x-www-form-urlencoded"}).status_code==422
