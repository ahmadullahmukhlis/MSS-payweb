from sqlalchemy import create_engine
from sqlalchemy.orm import Session,Mapped,mapped_column
from pyweb.database import Model

class Value1377(Model):
    __tablename__="value_1377"
    id:Mapped[int]=mapped_column(primary_key=True)

def test_value_respects_zero_row_limit():
    engine=create_engine("sqlite://")
    Value1377.__table__.create(engine)
    with Session(engine) as session:
        session.add(Value1377(id=7))
        session.flush()
        query=Value1377.query(session)
        assert query.value("id")==7
        assert query.limit(0).value("id") is None
    engine.dispose()
