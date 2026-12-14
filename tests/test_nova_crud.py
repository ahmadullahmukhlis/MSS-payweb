import pytest
from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Mapped,mapped_column
from pyweb import Database,Model
from pyweb.nova_resources import Resource,AdminResources
from pyweb.nova_crud import CRUD,Mutation
class Item(Model):
    __tablename__="nova_crud_test"
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[int]
    name:Mapped[str]
class Data(BaseModel):
    name:str
class Empty(BaseModel):pass
def test_crud_scope():
    db=Database("sqlite://");Item.__table__.create(db.engine)
    registry=AdminResources(db,{"items":Resource(Item,("name",),lambda u:Item.owner==u,lambda u,a:True)})
    service=CRUD(registry,{("items","create"):Mutation(Data,lambda s,u,d:Item(owner=u,name=d.name)),
        ("items","update"):Mutation(Data,lambda s,u,r,d:setattr(r,"name",d.name)),
        ("items","delete"):Mutation(Empty,lambda s,u,r,d:s.delete(r))})
    try:
        identity=service.execute(1,"items","create",{"name":"A"})["id"]
        with pytest.raises(HTTPException):service.execute(2,"items","update",{"name":"B"},identity)
        assert service.execute(1,"items","update",{"name":"C"},identity)["fields"]["name"]=="C"
        assert service.execute(1,"items","delete",{},identity)["deleted"]
    finally:db.engine.dispose()

def test_delete_callback_cannot_report_success_after_noop_or_scope_change():
    db=Database("sqlite://");Item.__table__.create(db.engine)
    registry=AdminResources(db,{"items":Resource(Item,("name",),lambda u:Item.owner==u,lambda u,a:True)})
    try:
        with db.transaction() as s:s.add(Item(id=1,owner=1,name="A"))
        for handler in (lambda s,u,r,d:None,lambda s,u,r,d:setattr(r,"owner",2)):
            service=CRUD(registry,{("items","delete"):Mutation(Empty,handler)})
            with pytest.raises(HTTPException) as err:service.execute(1,"items","delete",{},1)
            assert err.value.status_code==409
            with db.transaction() as s:assert s.get(Item,1).owner==1
        service=CRUD(registry,{("items","delete"):Mutation(Empty,lambda s,u,r,d:s.delete(r))})
        assert service.execute(1,"items","delete",{},1)["deleted"]
        with db.transaction() as s:assert s.get(Item,1) is None
    finally:db.engine.dispose()
