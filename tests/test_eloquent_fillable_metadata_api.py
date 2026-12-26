import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel

class Item(EloquentModel):
    __tablename__ = "eloquent_fillable_metadata_api_l"
    __fillable__ = ("name",)
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]

def test_integration():
    db = Database("sqlite:///:memory:")
    Model.metadata.create_all(db.engine, tables=[Item.__table__])
    try:
        with Eloquent.transaction(db):
            assert Item.is_fillable("name")
            assert not Item.is_fillable("id")
            assert Item.fillable_fields() == ("name",)
            assert Item.unfillable_fields({"id": 1}) == ("id",)
            assert Item.fillable_values({"name": "alpha", "id": 1}) == {"name": "alpha"}
    finally:
        db.dispose()
