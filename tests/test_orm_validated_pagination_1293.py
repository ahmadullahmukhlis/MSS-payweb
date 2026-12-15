import pytest
from sqlalchemy import String,create_engine
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model

class Ordered1293(Model):
    __tablename__="ordered_1293"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String)

def test_order_and_pagination_validation():
    engine=create_engine("sqlite://")
    Ordered1293.__table__.create(engine)
    with Session(engine) as session:
        session.add_all([Ordered1293(name="B"),Ordered1293(name="A")])
        session.flush()
        query=Ordered1293.query(session)
        assert [row.name for row in query.order_by("name").paginate(1,1)]==["A"]
        for page in (True,0,1.5,2**63):
            with pytest.raises(ValueError):query.paginate(page,1)
        with pytest.raises(ValueError):query.limit(True)
        with pytest.raises(ValueError):query.order_by("name",descending="false")
        with pytest.raises((ValueError,TypeError)):query.order_by("query")
    engine.dispose()
