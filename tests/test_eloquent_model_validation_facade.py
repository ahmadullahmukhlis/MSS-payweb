from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel


class Item(EloquentModel):
    __tablename__ = "eloquent_model_validation_facade"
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
            assert "name" in Item.model_writable_fields()
            assert Item.model_column_contract()
    finally:
        db.dispose()
