import pytest
from sqlalchemy import Integer,String,ForeignKey,create_engine
from sqlalchemy.orm import Mapped,mapped_column,relationship,Session
from pyweb.database import Model

class ResourceParent(Model):
    __tablename__="orm_resource_parent_explicit"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    label:Mapped[str]=mapped_column(String)
    secret:Mapped[str]=mapped_column(String)
    children:Mapped[list["ResourceChild"]]=relationship(back_populates="parent")

class ResourceChild(Model):
    __tablename__="orm_resource_child_explicit"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    parent_id:Mapped[int]=mapped_column(ForeignKey("orm_resource_parent_explicit.id"))
    parent:Mapped[ResourceParent]=relationship(back_populates="children")

def test_explicit_resource_serialization():
    engine=create_engine("sqlite://")
    try:
        ResourceParent.__table__.create(engine)
        ResourceChild.__table__.create(engine)
        with Session(engine) as s:
            row=ResourceParent(label="example",secret="hidden",children=[ResourceChild()])
            s.add(row);s.flush()
            assert row.to_resource_dict(fields=["label","secret"],relations={"children":{"fields":["id"]}})=={"label":"example","children":[{"id":row.children[0].id}]}
            with pytest.raises(ValueError):row.to_resource_dict(fields=["unknown"])
            with pytest.raises(ValueError):row.to_resource_dict(fields=["id"],relations={"children":{"fields":["id"],"relations":{"parent":{"fields":["id"]}}}})
            s.expire(row,["children"])
            with pytest.raises(ValueError):row.to_resource_dict(fields=["id"],relations={"children":{"fields":["id"]}})
            s.expire(row,["label"])
            with pytest.raises(ValueError):row.to_resource_dict(fields=["label"])
    finally:engine.dispose()
