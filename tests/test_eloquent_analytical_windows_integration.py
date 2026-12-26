from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel


class Item(EloquentModel):
    __tablename__ = "eloquent_analytical_windows_examples"
    __fillable__ = ("name", "score")
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    score: Mapped[int]


def test_integration():
    db = Database("sqlite:///:memory:")
    Model.metadata.create_all(db.engine, tables=[Item.__table__])
    try:
        with Eloquent.transaction(db):
            item = Item.create(name="a", score=2)
            assert Item.scalar_require_one("score") == 2
            assert Item.scalar_value("score", single_row=True) == 2
            assert Item.window_row_numbers(fields=["name"], order_by=["id"]) == [{"name": "a", "window_value": 1}]
            assert Item.ranked_records(fields=["name"], order_by="score") == [{"name": "a", "row_rank": 1}]
    finally:
        db.dispose()
