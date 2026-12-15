from sqlalchemy import String,create_engine
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model

class Substring1189(Model):
    __tablename__="substring_1189"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String(80))

def test_literal_substring():
    engine=create_engine("sqlite://")
    Substring1189.__table__.create(engine)
    with Session(engine) as session:
        session.add_all([Substring1189(name="a%b"),Substring1189(name="axb")])
        session.flush()
        query=Substring1189.query(session)
        assert [row.name for row in query.where_contains("name","%").get()]==["a%b"]
        assert query.count()==2
    engine.dispose()
