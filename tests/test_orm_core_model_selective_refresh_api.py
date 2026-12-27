import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model

class Item(Model):
    __tablename__="model_selective_refresh_api"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]

def test_model_api():
    engine=create_engine("sqlite://")
    Item.__table__.create(engine)
    try:
        with Session(engine) as session:
            item=Item(id=1,name="a")
            assert item.lifecycle_state()=="transient"
            session.add(item)
            session.flush()
            assert item.lifecycle_state()=="persistent"
            assert item.loaded_snapshot("name")=={"name":"a"}
            item.expire_fields(session,"name")
            assert item.refresh_fields(session,"name") is item
            assert item.loaded_snapshot("name")=={"name":"a"}
            item.name="b"
            with pytest.raises(ValueError):item.expire_fields(session,"name")
    finally:engine.dispose()
