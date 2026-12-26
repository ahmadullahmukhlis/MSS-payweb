from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel


class Item(EloquentModel):
    __tablename__ = "eloquent_relationship_entrypoints_facade"
    __fillable__ = ("name", "score")
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    score: Mapped[int]


def test_facade():
    db = Database("sqlite:///:memory:")
    Model.metadata.create_all(db.engine, tables=[Item.__table__])
    try:
        with Eloquent.transaction(db):
            item = Item.create(name="a", score=2)
            assert Item.limit(1).first() is item
            assert Item.offset(1).first() is None
            assert Item.filter(Item.score == 2).count() == 1
    finally:
        db.dispose()
