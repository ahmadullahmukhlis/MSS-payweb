import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel


class NestedExample(EloquentModel):
    __tablename__ = "eloquent_nested_transaction_examples"
    __fillable__ = ("name",)
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]


@pytest.fixture
def db():
    database = Database("sqlite:///:memory:")
    Model.metadata.create_all(database.engine, tables=[NestedExample.__table__])
    yield database
    database.dispose()


def test_nested_savepoint(db):
    with Eloquent.transaction(db) as outer:
        NestedExample.create(name="outer")
        with Eloquent.transaction(db) as inner:
            assert inner is outer
            NestedExample.create(name="inner")
        with pytest.raises(RuntimeError, match="abort"):
            with Eloquent.transaction(db):
                NestedExample.create(name="discard")
                raise RuntimeError("abort")
        assert NestedExample.count() == 2
    with Eloquent.transaction(db):
        assert set(NestedExample.pluck("name")) == {"outer", "inner"}


def test_outer_rollback_after_nested_success(db):
    with pytest.raises(RuntimeError, match="abort"):
        with Eloquent.transaction(db):
            with Eloquent.transaction(db):
                NestedExample.create(name="discard")
            raise RuntimeError("abort")
    with Eloquent.transaction(db):
        assert NestedExample.count() == 0


def test_database_switch_rejected(db):
    other = Database("sqlite:///:memory:")
    try:
        with Eloquent.transaction(db):
            with pytest.raises(RuntimeError, match="Cannot switch databases"):
                with Eloquent.transaction(other):
                    pytest.fail("unexpected transaction")
            assert NestedExample.count() == 0
    finally:
        other.dispose()
