import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel

class Item(EloquentModel):
    __tablename__ = "eloquent_deterministic_pagination_j"
    __fillable__ = ("name",)
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]

def test_integration():
    db = Database("sqlite:///:memory:")
    Model.metadata.create_all(db.engine, tables=[Item.__table__])
    with Eloquent.transaction(db) as session:
        Item.create(name="first")
        Item.create(name="second")
        result = Item.paginate_with_total(page=2, per_page=1)
        assert result["total"] == 2
        assert result["last_page"] == 2
        assert result["data"][0].name == "second"
        assert Item.simple_paginate(page=1, per_page=1) is not None
    db.dispose()
