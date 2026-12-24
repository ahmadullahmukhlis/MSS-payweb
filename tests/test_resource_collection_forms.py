from fastapi import FastAPI, Header
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field
from sqlalchemy import JSON
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.generated_routes import crud_router
from pyweb.resource_collections import MultiSelectField, RepeaterField
from pyweb.resource_tables import TableContract


class CollectionChoice(Model):
    __tablename__ = "collection_test_choices"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    owner: Mapped[int]


class CollectionOrder(Model):
    __tablename__ = "collection_test_orders"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    owner: Mapped[int] = mapped_column(default=1)
    choices: Mapped[list] = mapped_column(JSON)
    items: Mapped[list] = mapped_column(JSON)


class Item(BaseModel):
    product: str = Field(min_length=1)
    quantity: int = Field(gt=0)


class Payload(BaseModel):
    name: str
    choices: list[int]
    items: list[dict]


def test_collection_contracts(tmp_path):
    db = Database("sqlite:///" + str(tmp_path / "collections.sqlite"))
    CollectionChoice.__table__.create(db.engine)
    CollectionOrder.__table__.create(db.engine)
    with db.transaction() as session:
        CollectionChoice.create(session, id=1, name="Allowed A", owner=1)
        CollectionChoice.create(session, id=2, name="Allowed B", owner=1)
        CollectionChoice.create(session, id=3, name="Private", owner=2)

    def current_user(authorization: str | None = Header(default=None)):
        return 1 if authorization == "Bearer test" else None

    app = FastAPI()
    app.include_router(crud_router(
        db, CollectionOrder, Payload, Payload, path="/api/orders",
        current_user=current_user,
        scope=lambda q,u,r:q.where("owner",u),
        authorize=lambda u,a,r:u==1,
        contract=TableContract(fields=("id","name","choices","items"), writable=("name","choices","items")),
        collections={
            "choices":MultiSelectField(CollectionChoice,"name",lambda q,u,r:q.where("owner",u),max_items=2),
            "items":RepeaterField(Item,({"name":"product","label":"Product","required":True},{"name":"quantity","label":"Quantity","type":"number","min":1}),min_rows=1,max_rows=2),
        },
    ))
    headers={"Authorization":"Bearer test"}
    base="/api/orders"
    try:
        with TestClient(app) as client:
            assert client.get(base+"/_options/choices").status_code==401
            meta=client.get(base+"/_schema",headers=headers).json()
            fields={f["key"]:f for f in meta["createSchema"]}
            assert fields["choices"]["type"]=="server-multi-select"
            assert fields["items"]["type"]=="repeater"
            lookup=client.get(base+"/_options/choices",params={"page_size":1,"selected_ids":"2,3"},headers=headers).json()
            assert lookup["total"]==2
            assert lookup["selected_items"]==[{"value":"2","label":"Allowed B"}]
            payload={"name":"Order","choices":[1,2],"items":[{"product":"A","quantity":2}]}
            created=client.post(base,json=payload,headers=headers)
            assert created.status_code==201
            identity=created.json()["id"]
            for invalid in ([1,3],[1,1],[1,2,3]):
                assert client.put(f"{base}/{identity}",json={**payload,"choices":invalid},headers=headers).status_code==422
            bad=client.put(f"{base}/{identity}",json={**payload,"items":[{"product":"A","quantity":0}]},headers=headers)
            assert bad.status_code==422
            assert bad.json()["detail"][0]["loc"]==["body","items",0,"quantity"]
            stored=client.get(f"{base}/{identity}",headers=headers).json()
            assert stored["choices"]==[1,2]
            assert stored["items"]==payload["items"]
            updated=client.put(f"{base}/{identity}",json={**payload,"choices":[2],"items":[{"product":"B","quantity":4}]},headers=headers)
            assert updated.status_code==200
            assert updated.json()["choices"]==[2]
            assert updated.json()["items"]==[{"product":"B","quantity":4}]
    finally:
        db.dispose()
