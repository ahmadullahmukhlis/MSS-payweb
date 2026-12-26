import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel

class Item(EloquentModel):
    __tablename__ = "eloquent_model_identity_comparison_k"
    __fillable__ = ("name",)
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]

def test_integration():
    db = Database("sqlite:///:memory:")
    Model.metadata.create_all(db.engine, tables=[Item.__table__])
    try:
        with Eloquent.transaction(db):
            first = Item.create(name="alpha")
            second = Item.create(name="beta")
            assert first.is_same_model(Item.find(first.id))
            assert first.is_not_same_model(second)
            assert not Item(name="pending").is_same_model(Item(name="pending"))
            assert not first.is_same_model(None)
    finally:
        db.dispose()
