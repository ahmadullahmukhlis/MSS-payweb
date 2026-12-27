import pytest
from sqlalchemy import ForeignKey, Integer, create_engine
from sqlalchemy.orm import Mapped, mapped_column, relationship, Session
from pyweb.database import Model

class ComposeParent(Model):
    __tablename__="orm_compose_parent"
    id: Mapped[int]=mapped_column(Integer,primary_key=True)
    children: Mapped[list["ComposeChild"]]=relationship()
    notes: Mapped[list["ComposeNote"]]=relationship()

class ComposeChild(Model):
    __tablename__="orm_compose_child"
    id: Mapped[int]=mapped_column(Integer,primary_key=True)
    parent_id: Mapped[int]=mapped_column(ForeignKey("orm_compose_parent.id"))

class ComposeNote(Model):
    __tablename__="orm_compose_note"
    id: Mapped[int]=mapped_column(Integer,primary_key=True)
    parent_id: Mapped[int]=mapped_column(ForeignKey("orm_compose_parent.id"))

def test_relationship_composition():
    engine=create_engine("sqlite://")
    try:
        for model in (ComposeParent,ComposeChild,ComposeNote):
            model.__table__.create(engine)
        with Session(engine) as session:
            session.add_all([ComposeParent(id=1,children=[ComposeChild(id=10)],notes=[ComposeNote()]),ComposeParent(id=2,children=[ComposeChild(id=20)]),ComposeParent(id=3)])
            session.flush()
            q=ComposeParent.query(session)
            assert q.where_any_related("children","notes").count()==2
            assert q.where_all_related("children","notes").count()==1
            assert q.where_no_related("children","notes").count()==1
            assert q.related_exists("children",ComposeChild.id==20)
            assert not q.where_key(3).related_exists("children")
            assert q.where_has_mapped({"children":[ComposeChild.id==20],"notes":[]},match_all=False).count()==2
            assert q.where_has_mapped({"children":[ComposeChild.id==10],"notes":[]}).count()==1
            assert q.count()==3
            with pytest.raises(ValueError):q.where_any_related()
            with pytest.raises(ValueError):q.where_has_mapped({"invalid":[]})
            with pytest.raises(ValueError):q.where_has_mapped({"children":None})
    finally:engine.dispose()
