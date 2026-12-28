import os
import pytest
from sqlalchemy import ForeignKey,Table,Column,Integer,String,and_
from sqlalchemy.orm import Mapped, mapped_column, relationship, foreign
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
    remarks: Mapped[list["AcceptanceRemark"]] = relationship(
        primaryjoin=lambda:and_(AcceptanceParent.id==foreign(AcceptanceRemark.owner_id),
                                AcceptanceRemark.owner_type=="parent"),viewonly=True)
    notes: Mapped[list["AcceptanceNote"]] = relationship(
        secondary=lambda:AcceptanceChild.__table__,
        primaryjoin=lambda:and_(AcceptanceParent.id==AcceptanceChild.parent_id,
                                AcceptanceChild.deleted_at.is_(None)),
        secondaryjoin=lambda:AcceptanceChild.id==AcceptanceNote.child_id,
        viewonly=True)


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
    remarks:Mapped[list["AcceptanceRemark"]]=relationship(
        primaryjoin=lambda:and_(AcceptanceTag.id==foreign(AcceptanceRemark.owner_id),
                                AcceptanceRemark.owner_type=="tag"),viewonly=True)


class AcceptanceRemark(EloquentModel):
    __tablename__="acceptance_rel_remark"
    __fillable__=("owner_type","owner_id","body")
    id:Mapped[int]=mapped_column(primary_key=True)
    owner_type:Mapped[str]=mapped_column(String(20))
    owner_id:Mapped[int]
    body:Mapped[str]=mapped_column(String(100))


class AcceptanceNote(EloquentModel):
    __tablename__="acceptance_rel_note"
    __fillable__=("child_id","body")
    id:Mapped[int]=mapped_column(primary_key=True)
    child_id:Mapped[int]=mapped_column(ForeignKey("acceptance_rel_child.id"))
    body:Mapped[str]=mapped_column(String(100))

@pytest.fixture
def db():
    db = Database(os.environ.get("MSS_ORM_TEST_DATABASE","sqlite:///:memory:"))
    tables=[AcceptanceParent.__table__,AcceptanceChild.__table__,AcceptanceProfile.__table__,AcceptanceTag.__table__,acceptance_tags,AcceptanceRemark.__table__,AcceptanceNote.__table__]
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


def test_polymorphic_discriminator_filters_and_eager_loading(db):
    # Two independent owner tables deliberately share the same numeric key.
    with Eloquent.transaction(db) as session:
        session.add_all([AcceptanceParent(id=101,name="parent"),
                         AcceptanceParent(id=102,name="empty"),
                         AcceptanceTag(id=101,name="tag")])
        session.flush()
        AcceptanceRemark.create(owner_type="parent",owner_id=101,body="parent remark")
        AcceptanceRemark.create(owner_type="tag",owner_id=101,body="tag remark")
        AcceptanceRemark.create(owner_type="unknown",owner_id=101,body="unrelated")
        session.expire_all()
        parent=AcceptanceParent.with_related("remarks").where_key(101).first()
        tag=AcceptanceTag.with_related("remarks").where_key(101).first()
        assert parent.relationship_loaded("remarks") and tag.relationship_loaded("remarks")
        assert [row.body for row in parent.remarks]==["parent remark"]
        assert [row.body for row in tag.remarks]==["tag remark"]
        assert AcceptanceParent.where_has("remarks",AcceptanceRemark.body=="tag remark").get()==[]
        assert AcceptanceTag.where_has("remarks",AcceptanceRemark.body=="parent remark").get()==[]
        assert AcceptanceParent.where_has("remarks").get()==[parent]
        assert [row.id for row in AcceptanceParent.where_doesnt_have("remarks").get()]==[102]
        assert AcceptanceParent.where_related_count("remarks",">=",2).get()==[]


def test_mapped_through_relationship_filters_and_eager_loading(db):
    with Eloquent.transaction(db) as session:
        parent=AcceptanceParent.create(name="parent")
        other=AcceptanceParent.create(name="other")
        child=AcceptanceChild.create(parent_id=parent.id,name="active")
        deleted=AcceptanceChild.create(parent_id=parent.id,name="deleted")
        unrelated=AcceptanceChild.create(parent_id=other.id,name="unrelated")
        AcceptanceNote.create(child_id=child.id,body="visible")
        AcceptanceNote.create(child_id=deleted.id,body="hidden")
        AcceptanceNote.create(child_id=unrelated.id,body="other")
        deleted.delete()
        key=parent.id
        session.expire_all()
        loaded=AcceptanceParent.with_related("notes").where_key(key).first()
        assert loaded.relationship_loaded("notes")
        assert [note.body for note in loaded.notes]==["visible"]
        assert AcceptanceParent.where_has("notes",AcceptanceNote.body=="visible").get()==[loaded]
        assert AcceptanceParent.where_has("notes",AcceptanceNote.body=="hidden").get()==[]
        assert AcceptanceParent.where_related_count("notes",">=",2).get()==[]
