from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel


class Item(EloquentModel):
    __tablename__ = "eloquent_search_filters_facade"
    __fillable__ = ("name", "score")
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    score: Mapped[int]


def test_facade():
    db = Database("sqlite:///:memory:")
    Model.metadata.create_all(db.engine, tables=[Item.__table__])
    try:
        with Eloquent.transaction(db):
            item = Item.create(name="alpha", score=2)
            assert Item.search_model_filter(["name"], "alp").count() == 1
    finally:
        db.dispose()
