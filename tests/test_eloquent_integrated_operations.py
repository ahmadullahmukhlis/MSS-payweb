import pytest
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import ForeignKey
from pyweb.database import Database, SoftDeletes
from pyweb.eloquent import Eloquent, EloquentModel

class IntegratedParent(SoftDeletes, EloquentModel):
    __tablename__ = "eloquent_integrated_parents"
    __fillable__ = ("name",)
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    children: Mapped[list["IntegratedChild"]] = relationship(back_populates="parent")

class IntegratedChild(EloquentModel):
    __tablename__ = "eloquent_integrated_children"
    __fillable__ = ("parent_id",)
    id: Mapped[int] = mapped_column(primary_key=True)
    parent_id: Mapped[int] = mapped_column(ForeignKey("eloquent_integrated_parents.id"))
    parent: Mapped[IntegratedParent] = relationship(back_populates="children")

@pytest.fixture
def db(tmp_path):
    database = Database("sqlite:///" + str(tmp_path / "integrated.db"))
    IntegratedParent.__table__.create(database.engine)
    IntegratedChild.__table__.create(database.engine)
    try:
        yield database
    finally:
        database.dispose()

def test_model_lookup_and_counts(db):
    with Eloquent.transaction(db):
        assert not IntegratedParent.exists()
        assert IntegratedParent.first() is None
        first = IntegratedParent.create(name="first")
        second = IntegratedParent.create(name="second")
        assert IntegratedParent.find_or_fail(first.id) is first
        assert IntegratedParent.find_many([second.id]) == [second]
        assert IntegratedParent.find_many([]) == []
        assert IntegratedParent.count() == 2
        assert IntegratedParent.exists()
        assert IntegratedParent.first() in (first, second)

def test_relationship_entrypoints(db):
    with Eloquent.transaction(db):
        parent = IntegratedParent.create(name="parent")
        IntegratedParent.create(name="empty")
        child = IntegratedChild.create(parent_id=parent.id)
        assert IntegratedParent.where_has("children").get() == [parent]
        assert child in IntegratedParent.with_related("children").where_key(parent.id).first().children

def test_soft_delete_entrypoints(db):
    with Eloquent.transaction(db):
        parent = IntegratedParent.create(name="deleted")
        parent.delete()
        assert IntegratedParent.count() == 0
        assert IntegratedParent.with_trashed().count() == 1
        assert IntegratedParent.only_trashed().get() == [parent]

def test_pagination_and_explicit_session(db):
    with db.transaction() as session:
        IntegratedParent.create(session, name="one")
        IntegratedParent.create(session, name="two")
        page = IntegratedParent.paginate(1, 1, session=session)
        assert page["total"] == 2
        assert len(page["data"]) == 1
        assert IntegratedParent.count(session=session) == 2
    with pytest.raises(RuntimeError, match="Eloquent.transaction"):
        IntegratedParent.count()
