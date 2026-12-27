import pytest
from sqlalchemy import Integer,String,create_engine
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model

class ResourceRow(Model):
    __tablename__="orm_sync_resource_row"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    name:Mapped[str]=mapped_column(String)
    secret:Mapped[str]=mapped_column(String)

def test_resource_rows():
    engine=create_engine("sqlite://")
    try:
        ResourceRow.__table__.create(engine)
        with Session(engine) as s:
            s.add_all([ResourceRow(id=1,name="one",secret="x"),ResourceRow(id=2,name="two",secret="y")])
            s.flush()
            q=ResourceRow.query(s).order_by("id")
            assert q.resource_rows(fields=["id","name","secret"])==[{"id":1,"name":"one"},{"id":2,"name":"two"}]
            assert q.where_key(2).resource_rows(fields=["name"])==[{"name":"two"}]
            with pytest.raises(ValueError):q.resource_rows(fields=["unknown"])
            with pytest.raises(ValueError):q.resource_rows(fields=["id"],maximum=1)
    finally:engine.dispose()
