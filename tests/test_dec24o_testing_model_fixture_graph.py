import pytest
from sqlalchemy import select,String
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Database,Model
from pyweb.testing_model_fixture_graph import Ref,fixture_order,build_fixtures,fixture_savepoint

class Parent(Model):
    __tablename__="fixture_preflight_parent"
    id:Mapped[int]=mapped_column(primary_key=True)
    label:Mapped[str|None]=mapped_column(String(80),unique=True,nullable=True)

class Child(Model):
    __tablename__="fixture_preflight_child"
    id:Mapped[int]=mapped_column(primary_key=True)
    parent_id:Mapped[int]

def setup():
    db=Database("sqlite://")
    Parent.__table__.create(db.engine)
    Child.__table__.create(db.engine)
    return db

def test_invalid_reference_column_preflight():
    db=setup()
    with db.transaction() as s:
        nodes={"parent":(Parent,{}),"child":(Child,{"parent_id":Ref("parent","missing")})}
        with pytest.raises(ValueError,match="column"):build_fixtures(s,nodes)
        assert not s.scalars(select(Parent)).all()

def test_savepoint_rolls_back_failed_graph():
    db=setup()
    with db.transaction() as s:
        nodes={"parent":(Parent,{"id":1,"label":"same"}),"duplicate":(Parent,{"id":2,"label":"same"})}
        from sqlalchemy.exc import IntegrityError
        with pytest.raises(IntegrityError):fixture_savepoint(s,nodes)
        assert not s.scalars(select(Parent)).all()
        assert fixture_savepoint(s,{"ok":(Parent,{"id":2})})["ok"].id==2

def test_plain_sqlalchemy_session_outer_rollback():
    db=setup()
    with Session(db.engine) as s:
        fixture_savepoint(s,{"parent":(Parent,{"id":1})})
        s.rollback()
    with Session(db.engine) as s:
        assert not s.scalars(select(Parent)).all()

def test_dirty_session_refused_without_flush():
    db=setup()
    with db.transaction() as s:
        s.add(Parent(id=1))
        with pytest.raises(ValueError,match="pending"):fixture_savepoint(s,{"other":(Parent,{})})
        assert len(s.new)==1
