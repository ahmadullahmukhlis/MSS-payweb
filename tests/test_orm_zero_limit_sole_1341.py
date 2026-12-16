import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session,Mapped,mapped_column
from pyweb.database import Model

class Sole1341(Model):
    __tablename__="sole_1341"
    id:Mapped[int]=mapped_column(primary_key=True)

def test_sole_respects_existing_limits():
    engine=create_engine("sqlite://")
    Sole1341.__table__.create(engine)
    with Session(engine) as session:
        session.add_all([Sole1341(id=1),Sole1341(id=2)])
        session.flush()
        query=Sole1341.query(session).order_by("id")
        with pytest.raises(LookupError):query.sole()
        with pytest.raises(LookupError):query.limit(0).sole()
        assert query.limit(1).sole().id==1
    engine.dispose()
