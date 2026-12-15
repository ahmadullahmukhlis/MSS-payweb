import pytest
from sqlalchemy import String,create_engine
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model

class Sole1245(Model):
    __tablename__="sole_1245"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String)

def test_sole_value_requires_one_matching_row():
    engine=create_engine("sqlite://")
    Sole1245.__table__.create(engine)
    with Session(engine) as session:
        session.add_all([Sole1245(id=1,name="same"),Sole1245(id=2,name="same")])
        session.flush()
        query=Sole1245.query(session)
        assert query.where_key(1).sole_value("name")=="same"
        with pytest.raises(Exception):query.sole_value("name")
        with pytest.raises(Exception):query.where_key(3).sole_value("name")
    engine.dispose()
