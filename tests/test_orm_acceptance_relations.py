import pytest
from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from pyweb.database import Database, Model, SoftDeletes
from pyweb.eloquent import Eloquent, EloquentModel


class AcceptanceParent(EloquentModel):
    __tablename__ = "acceptance_rel_parent"
    __fillable__ = ("name",)
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    children: Mapped[list["AcceptanceChild"]] = relationship(back_populates="parent")


class AcceptanceChild(EloquentModel, SoftDeletes):
    __tablename__ = "acceptance_rel_child"
    __fillable__ = ("parent_id", "name")
    id: Mapped[int] = mapped_column(primary_key=True)
    parent_id: Mapped[int] = mapped_column(ForeignKey("acceptance_rel_parent.id"))
    name: Mapped[str]
    parent: Mapped[AcceptanceParent] = relationship(back_populates="children")


@pytest.fixture
def db():
    db = Database("sqlite:///:memory:")
    Model.metadata.create_all(db.engine, tables=[AcceptanceParent.__table__, AcceptanceChild.__table__])
    try:
        yield db
    finally:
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
