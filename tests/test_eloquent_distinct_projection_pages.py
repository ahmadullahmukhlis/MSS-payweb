import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel

class Item(EloquentModel):
    __tablename__ = "eloquent_distinct_projection_pages_m"
    __fillable__ = ("name", "score")
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    score: Mapped[int]

def test_integration():
    db = Database("sqlite:///:memory:")
    Model.metadata.create_all(db.engine, tables=[Item.__table__])
    try:
        with Eloquent.transaction(db):
            Item.create(name="alpha", score=1)
            Item.create(name="alpha", score=2)
            Item.create(name="beta", score=3)
            assert Item.distinct_scoped_count(["name"]) == 2
            assert len(Item.distinct_scoped_records(["name"])) == 2
            assert Item.distinct_scoped_page(["name"], page=1, per_page=1) is not None
    finally:
        db.dispose()
