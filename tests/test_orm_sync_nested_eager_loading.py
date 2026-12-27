import pytest
from sqlalchemy import ForeignKey,Integer,create_engine,inspect
from sqlalchemy.orm import Mapped,mapped_column,relationship,Session
from pyweb.database import Model,SoftDeletes

class EagerRoot(Model):
    __tablename__="orm_nested_eager_root"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    children:Mapped[list["EagerChild"]]=relationship()

class EagerChild(Model,SoftDeletes):
    __tablename__="orm_nested_eager_child"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    root_id:Mapped[int]=mapped_column(ForeignKey("orm_nested_eager_root.id"))
    leaves:Mapped[list["EagerLeaf"]]=relationship()

class EagerLeaf(Model):
    __tablename__="orm_nested_eager_leaf"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    child_id:Mapped[int]=mapped_column(ForeignKey("orm_nested_eager_child.id"))

def test_nested_eager_loading():
    engine=create_engine("sqlite://")
    try:
        for model in (EagerRoot,EagerChild,EagerLeaf):model.__table__.create(engine)
        with Session(engine) as session:
            active=EagerChild(id=10,leaves=[EagerLeaf(id=100)])
            deleted=EagerChild(id=20)
            session.add(EagerRoot(id=1,children=[active,deleted]))
            session.flush()
            deleted.delete(session)
            session.expunge_all()
            row=EagerRoot.query(session).with_related("children.leaves").first()
            assert [child.id for child in row.children]==[10]
            assert "leaves" not in inspect(row.children[0]).unloaded
            assert row.children[0].leaves[0].id==100
            session.expunge_all()
            row=EagerRoot.query(session).with_related_trashed("children").first()
            assert {child.id for child in row.children}=={10,20}
            for names in ((),("unknown",),("children","children")):
                with pytest.raises(ValueError):EagerRoot.query(session).with_related(*names)
    finally:engine.dispose()
