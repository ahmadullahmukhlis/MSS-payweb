import pytest
from sqlalchemy import inspect
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.attribute_casts import integer, trimmed_string
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel


class CastExample(EloquentModel):
    __tablename__ = "eloquent_model_cast_examples"
    __fillable__ = ("name", "score", "note")
    __casts__ = {"name": trimmed_string, "score": integer, "note": trimmed_string}
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    score: Mapped[int]
    note: Mapped[str | None]


def test_casted_model_operations():
    db = Database("sqlite:///:memory:")
    try:
        Model.metadata.create_all(db.engine, tables=[CastExample.__table__])
        draft = CastExample.make_casted(name=" draft ", score="10", note=None)
        assert inspect(draft).transient and draft.name == "draft" and draft.score == 10
        with Eloquent.transaction(db) as session:
            item = CastExample.create_casted(name=" test ", score="20", note=None)
            assert item.score == 20 and item.note is None
            assert item.fill_casted({"score": "30"}) is item
            with pytest.raises(ValueError):
                item.fill_casted({"name": "changed", "score": "invalid"})
            assert item.name == "test" and item.score == 30
            assert item.update_casted({"score": "40"}, session=session) is item
            assert item.score == 40
            with pytest.raises(ValueError):
                CastExample.cast_attributes({"id": 9})
        with Eloquent.transaction(db):
            assert CastExample.first().score == 40
    finally:
        db.dispose()


def test_cast_registry_rejects_unknown_columns_and_async_callbacks():
    class InvalidCastExample(EloquentModel):
        __tablename__ = "eloquent_invalid_cast_examples"
        __fillable__ = ("name",)
        __casts__ = {"missing": str}
        id: Mapped[int] = mapped_column(primary_key=True)
        name: Mapped[str]

    with pytest.raises(ValueError, match="Unknown cast column"):
        InvalidCastExample.cast_attributes({"name": "x"})

    async def invalid(value):
        return value

    class AsyncCastExample(EloquentModel):
        __tablename__ = "eloquent_async_cast_examples"
        __fillable__ = ("name",)
        __casts__ = {"name": invalid}
        id: Mapped[int] = mapped_column(primary_key=True)
        name: Mapped[str]

    with pytest.raises(TypeError, match="synchronous"):
        AsyncCastExample.cast_attributes({"name": "x"})
