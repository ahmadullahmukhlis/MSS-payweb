import os
import pytest
from sqlalchemy import ForeignKey,Table,Column,Integer,String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from pyweb.database import Database, Model, SoftDeletes
from pyweb.eloquent import Eloquent, EloquentModel


class AcceptanceParent(EloquentModel):
    __tablename__ = "acceptance_rel_parent"
    __fillable__ = ("name",)
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    children: Mapped[list["AcceptanceChild"]] = relationship(back_populates="parent")
    profile: Mapped["AcceptanceProfile | None"] = relationship(back_populates="parent")
    tags: Mapped[list["AcceptanceTag"]] = relationship(secondary=lambda:acceptance_tags,back_populates="parents")


class AcceptanceChild(EloquentModel, SoftDeletes):
    __tablename__ = "acceptance_rel_child"
    __fillable__ = ("parent_id", "name")
    id: Mapped[int] = mapped_column(primary_key=True)
    parent_id: Mapped[int] = mapped_column(ForeignKey("acceptance_rel_parent.id"))
    name: Mapped[str] = mapped_column(String(100))
    parent: Mapped[AcceptanceParent] = relationship(back_populates="children")


class AcceptanceProfile(EloquentModel):
    __tablename__="acceptance_rel_profile"
    __fillable__=("parent_id","name")
    id:Mapped[int]=mapped_column(primary_key=True)
    parent_id:Mapped[int]=mapped_column(ForeignKey("acceptance_rel_parent.id"),unique=True)
    name:Mapped[str]=mapped_column(String(100))
    parent:Mapped[AcceptanceParent]=relationship(back_populates="profile")

acceptance_tags=Table("acceptance_rel_tag_link",Model.metadata,
    Column("parent_id",Integer,ForeignKey("acceptance_rel_parent.id"),primary_key=True),
    Column("tag_id",Integer,ForeignKey("acceptance_rel_tag.id"),primary_key=True))

class AcceptanceTag(EloquentModel):
    __tablename__="acceptance_rel_tag"
    __fillable__=("name",)
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String(100))
    parents:Mapped[list[AcceptanceParent]]=relationship(secondary=acceptance_tags,back_populates="tags")

@pytest.fixture
def db():
    db = Database(os.environ.get("MSS_ORM_TEST_DATABASE","sqlite:///:memory:"))
    tables=[AcceptanceParent.__table__,AcceptanceChild.__table__,AcceptanceProfile.__table__,AcceptanceTag.__table__,acceptance_tags]
    Model.metadata.drop_all(db.engine,tables=tables)
    Model.metadata.create_all(db.engine,tables=tables)
    try:
        yield db
    finally:
        Model.metadata.drop_all(db.engine,tables=tables)
        db.dispose()


def test_relationship_existence_and_predicates(db):
    with Eloquent.transaction(db):
        parent = AcceptanceParent.create(name="with children")
        empty = AcceptanceParent.create(name="empty")
        AcceptanceChild.create(parent_id=parent.id, name="active")
        child = AcceptanceChild.create(parent_id=parent.id, name="deleted")
        child.delete()
        assert AcceptanceParent.where_has("children").get() == [parent]
        assert AcceptanceParent.where_doesnt_have("children").get() == [empty]
        assert AcceptanceParent.where_has("children", AcceptanceChild.name == "deleted").get() == []
        assert AcceptanceParent.where_has("children", AcceptanceChild.name == "deleted", include_deleted=True).get() == [parent]


def test_relationship_eager_loading_and_count(db):
    with Eloquent.transaction(db) as session:
        parent = AcceptanceParent.create(name="parent")
        key = parent.id
        AcceptanceChild.create(parent_id=key, name="active")
        session.expire_all()
        loaded = AcceptanceParent.with_related("children").where_key(key).first()
        assert loaded.relationship_loaded("children")
        assert [row.name for row in loaded.children] == ["active"]
        assert loaded.children[0].parent is loaded
        assert AcceptanceParent.where_related_count("children", ">=", 1).get() == [loaded]

def test_one_to_one_relationship(db):
    with Eloquent.transaction(db) as session:
        parent=AcceptanceParent.create(name="parent")
        profile=AcceptanceProfile.create(parent_id=parent.id,name="profile")
        key=parent.id;session.expire_all()
        loaded=AcceptanceParent.with_related("profile").where_key(key).first()
        assert loaded.relationship_loaded("profile")
        assert loaded.profile is profile and profile.parent is loaded

def test_many_to_many_relationship(db):
    with Eloquent.transaction(db) as session:
        first=AcceptanceParent.create(name="first")
        second=AcceptanceParent.create(name="second")
        tag=AcceptanceTag.create(name="shared")
        first.tags.append(tag);second.tags.append(tag);session.flush()
        key=first.id;session.expire_all()
        loaded=AcceptanceParent.with_related("tags").where_key(key).first()
        assert loaded.relationship_loaded("tags") and loaded.tags==[tag]
        assert {p.id for p in tag.parents}=={first.id,second.id}

def test_relationship_rollback(db):
    with Eloquent.transaction(db):
        key=AcceptanceParent.create(name="parent").id
    with pytest.raises(RuntimeError):
        with Eloquent.transaction(db):
            parent=AcceptanceParent.find(key);parent.tags.append(AcceptanceTag.create(name="temporary"))
            raise RuntimeError("rollback")
    with Eloquent.transaction(db):
        parent=AcceptanceParent.with_related("tags").where_key(key).first()
        assert parent.tags==[]
