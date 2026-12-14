import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy import String
from pyweb import Database,Model
from pyweb.nova_resources import Resource,AdminResources

class Record(Model):
    __tablename__="nova_test_records"
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[int]
    label:Mapped[str]=mapped_column(String(80))
    secret:Mapped[str]=mapped_column(String(80))

def test_resource_scope_and_projection():
    db=Database("sqlite://")
    Record.__table__.create(db.engine)
    try:
        with db.transaction() as s:s.add_all([Record(id=1,owner=1,label="A",secret="x"),Record(id=2,owner=2,label="B",secret="y")])
        service=AdminResources(db,{"records":Resource(Record,("label",),lambda u:Record.owner==u["id"],lambda u,a:u["admin"])})
        user={"id":1,"admin":True}
        assert service.page(user,"records")["data"]==[{"id":1,"fields":{"label":"A"}}]
        with pytest.raises(HTTPException):service.page({"id":1,"admin":False},"records")
        with pytest.raises(ValueError):Resource(Record,("secret",),lambda u:True,lambda u,a:True)
    finally:db.engine.dispose()
