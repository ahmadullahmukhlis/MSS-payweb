from decimal import Decimal
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel
from sqlalchemy.orm import Mapped, mapped_column, Session
from sqlalchemy import create_engine, Numeric
from sqlalchemy.pool import StaticPool
from pyweb.database import Model
from pyweb.generated_routes import crud_router
from pyweb.resource_tables import TableContract

class TablePackageProduct(Model):
    __tablename__="test_table_package_products"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
    price:Mapped[Decimal]=mapped_column(Numeric(10,2))
    active:Mapped[bool]
    owner:Mapped[int]

class Payload(BaseModel):
    name:str
    price:Decimal
    active:bool

def test_scoped_table_package():
    engine=create_engine("sqlite://",connect_args={"check_same_thread":False},poolclass=StaticPool)
    TablePackageProduct.__table__.create(engine)
    with Session(engine) as s:
        s.add_all([TablePackageProduct(name="Alpha",price=10,active=True,owner=1),TablePackageProduct(name="Beta",price=20,active=False,owner=1),TablePackageProduct(name="Alpha secret",price=10,active=True,owner=2)])
        s.commit()
    class DB:
        def dependency(self):
            with Session(engine) as s:
                yield s
                s.commit()
    contract=TableContract(fields=("id","name","price","active"),writable=("name","price","active"),searchable=("name",),sortable=("id","price","name"),filters=(("active","boolean"),("price","decimal")))
    app=FastAPI()
    app.include_router(crud_router(DB(),TablePackageProduct,Payload,Payload,path="/products",current_user=lambda:1,scope=lambda q,u,r:q.where("owner",u),authorize=lambda *args:True,contract=contract))
    client=TestClient(app)
    result=client.get("/products",params={"page_size":1,"sort":"price","direction":"desc"}).json()
    assert result["total"]==2 and result["data"][0]["name"]=="Beta"
    assert client.get("/products",params={"search":"Alpha","filter_active":"true"}).json()["total"]==1
    assert client.get("/products",params={"filter_price":"10.00"}).json()["total"]==1
    assert client.get("/products",params={"filter_owner":"2"}).status_code==422
    assert client.get("/products",params={"filter_active":"yes"}).status_code==422
    assert client.get("/products",params={"sort":"owner"}).status_code==422
    assert client.get("/products",params={"page_size":101}).status_code==422
    assert client.get("/products",params={"search":"%"}).json()["total"]==0
    assert client.post("/products",json={"name":"Invalid","price":"not a number","active":True}).status_code==422
    engine.dispose()
