import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel

class Item(EloquentModel):
    __tablename__ = "eloquent_model_change_inspection_j"
    __fillable__ = ("name",)
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]

def test_integration():
    db = Database("sqlite:///:memory:")
    Model.metadata.create_all(db.engine, tables=[Item.__table__])
    with Eloquent.transaction(db) as session:
        item = Item.create(name="first")
        assert item.is_clean()
        item.name = "second"
        assert item.is_dirty("name")
        assert item.get_dirty()["name"] == "second"
        assert item.get_original_attributes()["name"] == "first"
        session.flush()
        assert item.is_clean()
    db.dispose()
