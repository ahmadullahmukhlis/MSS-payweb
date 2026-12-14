import pytest
from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Mapped,mapped_column
from pyweb import Database,Model
from pyweb.nova_resources import AdminResources,Resource
from pyweb.nova_actions import Action,RecordActions
from pyweb.nova_bulk_actions import execute_bulk
class Row(Model):
    __tablename__="nova_bulk_test"
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[int]
    title:Mapped[str]
class Data(BaseModel):
    title:str
def test_bulk_rolls_back_when_one_record_denied():
    db=Database("sqlite://");Row.__table__.create(db.engine)
    registry=AdminResources(db,{"rows":Resource(Row,("title",),lambda u:Row.owner==u,lambda u,a:True)})
    service=RecordActions(registry,{("rows","rename"):Action(Data,lambda s,r,d:setattr(r,"title",d.title),lambda u,r:True)})
    try:
        with db.transaction() as s:s.add_all([Row(id=1,owner=1,title="old"),Row(id=2,owner=2,title="other"),Row(id=3,owner=1,title="old")])
        with pytest.raises(HTTPException):execute_bulk(service,1,"rows","rename",[1,2],{"title":"new"})
        assert service.detail(1,"rows",1)["fields"]["title"]=="old"
        assert execute_bulk(service,1,"rows","rename",[3,1],{"title":"new"})=={"completed":2}
        assert service.detail(1,"rows",3)["fields"]["title"]=="new"
    finally:db.engine.dispose()
