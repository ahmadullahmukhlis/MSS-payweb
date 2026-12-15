from sqlalchemy import String,create_engine
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model

class Exclusion1281(Model):
    __tablename__="exclusion_1281"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String)

def test_negative_literal_substring():
    engine=create_engine("sqlite://")
    Exclusion1281.__table__.create(engine)
    with Session(engine) as session:
        session.add_all([Exclusion1281(name="a%b"),Exclusion1281(name="axb")])
        session.flush()
        query=Exclusion1281.query(session)
        assert [row.name for row in query.where_not_contains("name","%").get()]==["axb"]
        assert query.count()==2
    engine.dispose()
