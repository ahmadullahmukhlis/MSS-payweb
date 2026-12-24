from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel
from sqlalchemy import create_engine, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, Session
from sqlalchemy.pool import StaticPool
from pyweb.database import Model
from pyweb.generated_routes import crud_router
from pyweb.resource_tables import TableContract
from pyweb.resource_relationships import RelationshipField

class RelatedCategory(Model):
    __tablename__="test_related_category"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
    tenant:Mapped[int]

class RelatedProduct(Model):
    __tablename__="test_related_product"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
    category_id:Mapped[int]=mapped_column(ForeignKey("test_related_category.id"))

class Payload(BaseModel):
    name:str
    category_id:int

def test_relationship_scope_and_metadata():
    engine=create_engine("sqlite://",connect_args={"check_same_thread":False},poolclass=StaticPool)
    RelatedCategory.__table__.create(engine)
    RelatedProduct.__table__.create(engine)
    with Session(engine) as s:
        s.add_all([RelatedCategory(id=1,name="Visible",tenant=1),RelatedCategory(id=2,name="Private",tenant=2)])
        s.commit()
    class DB:
        def dependency(self):
            with Session(engine) as s:
                yield s
                s.commit()
    contract=TableContract(fields=("id","name","category_id"),writable=("name","category_id"),filters=(("category_id","integer"),))
    app=FastAPI()
    app.include_router(crud_router(DB(),RelatedProduct,Payload,Payload,path="/products",current_user=lambda:1,scope=lambda q,u,r:q,authorize=lambda *args:True,contract=contract,relationships={"category_id":RelationshipField(RelatedCategory,"name",lambda q,u,r:q.where("tenant",u))}))
    client=TestClient(app)
    meta=client.get("/products/_schema").json()
    assert meta["columns"][2]["filterType"]=="relationship"
    assert meta["createSchema"][1]["options"]==[{"value":1,"label":"Visible"}]
    assert client.post("/products",json={"name":"Allowed","category_id":1}).status_code==201
    assert client.post("/products",json={"name":"Denied","category_id":2}).status_code==422
    assert client.get("/products",params={"filter_category_id":2}).status_code==422
    assert client.get("/products",params={"filter_category_id":1}).json()["total"]==1
    assert client.put("/products/1",json={"name":"Denied","category_id":2}).status_code==422
    with Session(engine) as s:
        s.add_all([RelatedCategory(id=i,name=f"Category {i}",tenant=1) for i in range(3,130)])
        s.commit()
    lookup=client.get("/products/_options/category_id",params={"page":2,"page_size":25,"selected":129})
    assert lookup.status_code==200
    assert len(lookup.json()["data"])==25
    assert lookup.json()["total"]==128
    assert lookup.json()["selected"]=={"value":"129","label":"Category 129"}
    assert client.get("/products/_options/category_id",params={"search":"Private","selected":2}).json()["selected"] is None
    assert client.get("/products/_options/category_id",params={"search":"Private"}).json()["total"]==0
    assert client.get("/products/_options/category_id",params={"page_size":101}).status_code==422
    assert client.get("/products/_options/unknown").status_code==404
    engine.dispose()
