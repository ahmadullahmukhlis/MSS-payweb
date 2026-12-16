import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session,Mapped,mapped_column
from pyweb.database import Model

class First1365(Model):
    __tablename__="first_1365"
    id:Mapped[int]=mapped_column(primary_key=True)

def test_first_preserves_zero_limit():
    engine=create_engine("sqlite://")
    First1365.__table__.create(engine)
    with Session(engine) as session:
        session.add(First1365(id=1))
        session.flush()
        query=First1365.query(session)
        assert query.first().id==1
        assert query.limit(0).first() is None
        with pytest.raises(LookupError):query.limit(0).first_or_fail()
    engine.dispose()
