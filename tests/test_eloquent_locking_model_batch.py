import pytest
from sqlalchemy import JSON
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel


class Item(EloquentModel):
    __tablename__ = "eloquent_locking_model_batch"
    __fillable__ = ("name", "score", "payload")
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    score: Mapped[int]
    payload: Mapped[dict] = mapped_column(JSON)


def test_model_integration():
    db = Database("sqlite:///:memory:")
    Model.metadata.create_all(db.engine, tables=[Item.__table__])
    try:
        with Eloquent.transaction(db):
            Item.create(name="ab", score=2, payload={"n": 2, "s": "ab", "b": True})
            for name in ("for_update", "shared_lock", "lock_model", "lock_require_transaction"):
                with pytest.raises(NotImplementedError):
                    getattr(Item, name)()
    finally:
        db.dispose()
