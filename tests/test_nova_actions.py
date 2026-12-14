import pytest
from pydantic import BaseModel
from fastapi import HTTPException
from sqlalchemy.orm import Mapped,mapped_column
from pyweb import Database,Model
from pyweb.nova_resources import Resource,AdminResources
from pyweb.nova_actions import Action,RecordActions

class Item(Model):
    __tablename__="nova_actions_test"
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[int]
    title:Mapped[str]

class Rename(BaseModel):
    title:str

def test_scoped_detail_and_typed_action():
    db=Database("sqlite://")
    Item.__table__.create(db.engine)
    with db.transaction() as s:s.add_all([Item(id=1,owner=1,title="A"),Item(id=2,owner=2,title="B")])
    resources=AdminResources(db,{"items":Resource(Item,("title",),lambda u:Item.owner==u,lambda u,a:True)})
    service=RecordActions(resources,{("items","rename"):Action(Rename,lambda s,row,data:setattr(row,"title",data.title),lambda u,row:u==row.owner)})
    try:
        assert service.detail(1,"items",1)["fields"]=={"title":"A"}
        assert service.execute(1,"items",1,"rename",{"title":"Changed"})=={"completed":True}
        assert service.detail(1,"items",1)["fields"]=={"title":"Changed"}
        with pytest.raises(HTTPException) as exc:service.execute(1,"items",2,"rename",{"title":"bad"})
        assert exc.value.status_code==404
        with pytest.raises(HTTPException):service.execute(1,"items",1,"rename",{"title":"bad","owner":2})
        assert service.detail(2,"items",2)["fields"]=={"title":"B"}
    finally:db.engine.dispose()
