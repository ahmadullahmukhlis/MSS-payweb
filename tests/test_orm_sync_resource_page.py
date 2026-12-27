import pytest
from sqlalchemy import Integer,String,create_engine
from sqlalchemy.orm import Session,Mapped,mapped_column
from pyweb.database import Model

class ResourcePageRecord(Model):
    __tablename__="orm_sync_resource_page"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    label:Mapped[str]=mapped_column(String)
    secret:Mapped[str]=mapped_column(String)

def test_resource_page():
    engine=create_engine("sqlite://")
    try:
        ResourcePageRecord.__table__.create(engine)
        with Session(engine) as s:
            s.add_all([ResourcePageRecord(id=i,label=str(i),secret="private") for i in (3,1,2)])
            s.flush()
            q=ResourcePageRecord.query(s)
            page=q.resource_page(1,2,fields=["id","secret"])
            assert page=={"data":[{"id":1},{"id":2}],"total":3,"page":1,"per_page":2,"last_page":2,"has_more":True}
            page=q.resource_page(2,2,fields=["id"])
            assert page["data"]==[{"id":3}]
            assert not page["has_more"]
            assert q.where_key(99).resource_page(fields=["id"])["data"]==[]
            with pytest.raises(ValueError):q.limit(1).resource_page(fields=["id"])
            with pytest.raises(ValueError):q.resource_page(0,fields=["id"])
            with pytest.raises(ValueError):q.resource_page(fields=["unknown"])
    finally:engine.dispose()
