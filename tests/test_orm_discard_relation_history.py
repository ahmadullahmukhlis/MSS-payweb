import pytest
from sqlalchemy import Integer,String,ForeignKey,create_engine
from sqlalchemy.orm import Mapped,mapped_column,relationship,Session
from pyweb.database import Model

class HistoryParent(Model):
    __tablename__="orm_history_parent_discard"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    label:Mapped[str]=mapped_column(String)
    children:Mapped[list["HistoryChild"]]=relationship()

class HistoryChild(Model):
    __tablename__="orm_history_child_discard"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    parent_id:Mapped[int]=mapped_column(ForeignKey("orm_history_parent_discard.id"))

def test_discard_and_history():
    engine=create_engine("sqlite://")
    try:
        HistoryParent.__table__.create(engine)
        HistoryChild.__table__.create(engine)
        with Session(engine) as s:
            row=HistoryParent(label="original",children=[])
            s.add(row);s.flush()
            row.label="changed"
            assert row.discard_changes(s,"label") is row
            assert row.label=="original"
            assert not row.relation_is_dirty("children")
            child=HistoryChild()
            row.children.append(child)
            assert row.relation_history("children")["added"]==(child,)
            assert row.relation_is_dirty("children")
            row.children.remove(child)
            assert not row.relation_is_dirty("children")
            s.expire(row,["children"])
            with pytest.raises(ValueError):row.relation_history("children")
    finally:engine.dispose()
