import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel

class Item(EloquentModel):
    __tablename__ = "eloquent_refresh_selected_fields_k"
    __fillable__ = ("name",)
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]

def test_integration():
    db = Database("sqlite:///:memory:")
    Model.metadata.create_all(db.engine, tables=[Item.__table__])
    try:
        with Eloquent.transaction(db):
            item = Item.create(name="alpha")
            item.expire_fields(["name"])
            assert "name" in item.unloaded_fields()
            item.refresh_fields(["name"])
            assert item.name == "alpha"
            assert "name" in item.loaded_fields()
            with pytest.raises(ValueError):
                item.refresh_fields(["unknown"])
    finally:
        db.dispose()
