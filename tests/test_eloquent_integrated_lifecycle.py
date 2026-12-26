import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model, SoftDeletes
from pyweb.eloquent import Eloquent, EloquentModel


class LifecycleExample(EloquentModel, SoftDeletes):
    __tablename__ = "eloquent_integrated_lifecycle_examples"
    __fillable__ = ("name",)
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]


@pytest.fixture
def db():
    database = Database("sqlite:///:memory:")
    Model.metadata.create_all(database.engine, tables=[LifecycleExample.__table__])
    yield database
    database.dispose()


def test_guarded_fill_update_and_original(db):
    with Eloquent.transaction(db):
        item = LifecycleExample.create(name="before")
        item.fill({"name": "changed"})
        assert item.get_original("name") == "before"
        assert item.is_dirty("name")
        with pytest.raises(ValueError):
            item.fill({"id": 99}, allowed={"id"})
        assert item.update({"name": "after"}) is item
        assert item.name == "after"


def test_identity_replication_and_refresh(db):
    with Eloquent.transaction(db):
        item = LifecycleExample.create(name="original")
        assert item.get_key() == item.id
        assert item.get_key_names() == ("id",)
        copied = item.replicate(overrides={"name": "copy"})
        assert copied.id is None
        assert copied.name == "copy"
        assert item.refresh() is item
        assert item.fresh() is item  # SQLAlchemy identity map semantics


def test_restore_and_force_delete(db):
    with Eloquent.transaction(db):
        item = LifecycleExample.create(name="original")
        key = item.id
        item.delete()
        assert LifecycleExample.find(key) is None
        assert item.restore() is item
        assert LifecycleExample.find(key) is item
        item.force_delete()
        assert LifecycleExample.find(key) is None


def test_explicit_session_and_missing_scope(db):
    with db.transaction() as session:
        item = LifecycleExample.create(session, name="original")
        assert item.update({"name": "explicit"}, session=session) is item
        assert item.refresh(session) is item
    with pytest.raises(RuntimeError):
        item.refresh()
