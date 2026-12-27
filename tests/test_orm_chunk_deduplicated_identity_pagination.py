from sqlalchemy import create_engine,ForeignKey
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model,Query
import pytest

class Parent(Model):
    __tablename__="chunk_unique_parent"
    id:Mapped[int]=mapped_column(primary_key=True)
class Child(Model):
    __tablename__="chunk_unique_child"
    id:Mapped[int]=mapped_column(primary_key=True)
    parent:Mapped[int]=mapped_column(ForeignKey("chunk_unique_parent.id"))

def test_joined_chunk_pages():
    engine=create_engine("sqlite://")
    Parent.__table__.create(engine)
    Child.__table__.create(engine)
    try:
        with Session(engine) as s:
            s.add_all([Parent(id=1),Parent(id=2)])
            s.flush()
            s.add_all([Child(id=1,parent=1),Child(id=2,parent=1),Child(id=3,parent=2)])
            s.flush()
            q=Parent.query(s)
            q=Query(Parent,s,q.statement.join(Child,Child.parent==Parent.id))
            assert [[x.id for x in page] for page in q.chunks(2)]==[[1,2]]
            with pytest.raises(ValueError):list(Query(Parent,s,q.statement.fetch(1)).chunks())
    finally:engine.dispose()
