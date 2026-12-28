from pathlib import Path
import ast
import pytest
from fastapi import FastAPI,APIRouter
from fastapi.testclient import TestClient
from pydantic import BaseModel,ConfigDict,Field
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy import String
from pyweb.cli import main
from pyweb.database import Database,Model
from pyweb.generated_routes import crud_router,register_controller

class GeneratedRouteProduct(Model):
    __tablename__="generated_route_products"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String(255))
class Input(BaseModel):
    model_config=ConfigDict(extra="forbid")
    name:str=Field(min_length=1,max_length=255)

@pytest.fixture
def setup():
    db=Database("sqlite://")
    GeneratedRouteProduct.__table__.create(db.engine)
    app=FastAPI()
    app.include_router(crud_router(db,GeneratedRouteProduct,Input,Input,path="/products",current_user=lambda:1,scope=lambda q,u,r:q.filter(GeneratedRouteProduct.name!="hidden"),authorize=lambda u,a,v:a!="delete" or v.name!="protected"))
    yield TestClient(app),db
    db.engine.dispose()

def test_generated_module(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path);Path("main.py").touch()
    assert main(["make:model","Product","-m","--routes"])==0
    path=Path("routes/generated/Product.py")
    ast.parse(path.read_text())
    assert "crud_router" in path.read_text()
    assert Path("app/requests/StoreProductRequest.py").exists()

def test_crud(setup):
    c,_=setup
    response=c.post("/products",json={"name":"Test"})
    assert response.status_code==201
    identity=response.json()["id"]
    assert c.get(f"/products/{identity}").json()["name"]=="Test"
    assert c.patch(f"/products/{identity}",json={"name":"Changed"}).status_code==200
    assert c.get("/products").json()["data"]==[{"id":identity,"name":"Changed"}]
    assert c.delete(f"/products/{identity}").status_code==204
    assert c.get(f"/products/{identity}").status_code==404

def test_validation(setup):
    c,_=setup
    assert c.post("/products",json={"name":"","unknown":True}).status_code==422

def test_scope(setup):
    c,db=setup
    with db.transaction() as s:identity=GeneratedRouteProduct.create(s,name="hidden").id
    assert c.get(f"/products/{identity}").status_code==404
    assert c.get("/products").json()=={"data":[],"total":0,"page":1,"page_size":100,"last_page":0}
    with db.transaction() as s:
        visible=GeneratedRouteProduct.create(s,name="visible").id
    assert c.get("/products").json()=={
        "data":[{"id":visible,"name":"visible"}],"total":1,"page":1,"page_size":100,"last_page":1}

def test_policy(setup):
    c,_=setup
    identity=c.post("/products",json={"name":"protected"}).json()["id"]
    assert c.delete(f"/products/{identity}").status_code==403

def test_controller_registration():
    class Controller:
        def index(self):return []
        def store(self):return {}
        def show(self,id:int):return {"id":id}
        def update(self,id:int):return {"id":id}
        def destroy(self,id:int):return {"id":id}
    router=APIRouter()
    register_controller(router,Controller(),path="/items",mode="api",current_user=lambda:None)
    app=FastAPI();app.include_router(router)
    assert TestClient(app).get("/items").status_code==401
