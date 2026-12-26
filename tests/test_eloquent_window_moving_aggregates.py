import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel

class Item(EloquentModel):
    __tablename__ = "eloquent_window_moving_aggregates_m"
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
            Item.create(name="beta", score=3)
            rows = Item.window_moving_sum(fields=["id", "score"], order_by=["id"], value_field="score", preceding=1)
            assert [row["window_value"] for row in rows] == [1, 4]
            rows = Item.window_moving_average(fields=["id", "score"], order_by=["id"], value_field="score", preceding=1)
            assert [row["window_value"] for row in rows] == [1, 2]
    finally:
        db.dispose()
