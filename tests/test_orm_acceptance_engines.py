import os
import pytest
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String
from pyweb.database import Database, Model, SoftDeletes
from pyweb.eloquent import Eloquent, EloquentModel


class EngineRecord(EloquentModel, SoftDeletes):
    __tablename__ = "mss_orm_engine_acceptance"
    __fillable__ = ("name", "score")
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    score: Mapped[int]


@pytest.fixture
def db():
    database = Database(os.environ.get("MSS_ORM_TEST_DATABASE", "sqlite:///:memory:"))
    tables = [EngineRecord.__table__]
    Model.metadata.drop_all(database.engine, tables=tables)
    Model.metadata.create_all(database.engine, tables=tables)
    try:
        yield database
    finally:
        Model.metadata.drop_all(database.engine, tables=tables)
        database.dispose()


def test_crud_aggregation_pagination(db):
    with Eloquent.transaction(db):
        first = EngineRecord.create(name="first", score=10)
        second = EngineRecord.create(name="second", score=20)
        assert EngineRecord.sum("score") == 30
        assert EngineRecord.where_greater_than("score", 10).get() == [second]
        assert EngineRecord.paginate_with_total(page=2, per_page=1)["data"] == [second]
        first.update({"score": 15})
        assert EngineRecord.sum("score") == 35


def test_soft_delete_restore_and_rollback(db):
    with Eloquent.transaction(db):
        key = EngineRecord.create(name="record", score=10).id
    with pytest.raises(RuntimeError, match="abort"):
        with Eloquent.transaction(db):
            EngineRecord.find(key).delete()
            assert EngineRecord.find(key) is None
            raise RuntimeError("abort")
    with Eloquent.transaction(db):
        record = EngineRecord.find(key)
        assert record is not None
        record.delete()
        assert EngineRecord.find(key) is None
        assert EngineRecord.only_trashed().where_key(key).first() is record
        record.restore()
        assert EngineRecord.find(key) is record
