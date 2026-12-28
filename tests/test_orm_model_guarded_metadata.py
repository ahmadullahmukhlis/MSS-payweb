import pytest
from sqlalchemy import Integer, String, ForeignKey, create_engine
from sqlalchemy.orm import Mapped, mapped_column, relationship, Session
from pyweb.database import Model

class MetadataParent(Model):
    __tablename__="orm_metadata_parent"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    label:Mapped[str]=mapped_column(String)
    children:Mapped[list["MetadataChild"]]=relationship(back_populates="parent")

class MetadataChild(Model):
    __tablename__="orm_metadata_child"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    parent_id:Mapped[int]=mapped_column(ForeignKey("orm_metadata_parent.id"))
    parent:Mapped[MetadataParent]=relationship(back_populates="children")

def test_guarded_metadata():
    engine=create_engine("sqlite://")
    try:
        MetadataParent.__table__.create(engine)
        MetadataChild.__table__.create(engine)
        with Session(engine) as s:
            row=MetadataParent(label="old")
            s.add(row);s.flush()
            assert row.persistent_identity_dict()=={"id":row.id}
            assert MetadataParent.mapped_columns()==("id","label")
            assert MetadataParent.primary_key_names()==("id",)
            assert MetadataParent.relationship_names()==("children",)
            assert not row.relation_is_loaded("children")
            assert row.children==[]
            assert row.relation_is_loaded("children")
            with pytest.raises(ValueError):row.relation_is_loaded("label")
            assert row.require_loaded_fields("label") is row
            assert row.compare_loaded_snapshot({"label":"old"})==()
            assert row.fill_if_unchanged({"label":"old"},{"label":"new"},allowed=["label"])
            assert row.loaded_field_changes("label")==("label",)
            assert row.selected_history("label")["label"]["added"]==("new",)
            assert not row.fill_if_unchanged({"label":"old"},{"label":"bad"},allowed=["label"])
    finally:engine.dispose()
