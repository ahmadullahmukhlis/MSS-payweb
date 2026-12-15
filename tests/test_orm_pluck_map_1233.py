import pytest
from sqlalchemy import String,create_engine
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model

class Projection1233(Model):
    __tablename__="projection_1233"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String)
    category:Mapped[str]=mapped_column(String)

def test_keyed_projection_preserves_filters():
    engine=create_engine("sqlite://")
    Projection1233.__table__.create(engine)
    with Session(engine) as session:
        session.add_all([Projection1233(id=1,name="A",category="x"),Projection1233(id=2,name="B",category="x"),Projection1233(id=3,name="C",category="y")])
        session.flush()
        query=Projection1233.query(session)
        assert query.where("category","x").pluck_map("name","id")=={1:"A",2:"B"}
        with pytest.raises(ValueError):query.pluck_map("name","category")
    engine.dispose()
