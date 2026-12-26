import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel

class Item(EloquentModel):
    __tablename__ = "eloquent_assignment_preview_api_l"
    __fillable__ = ("name",)
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]

def test_integration():
    db = Database("sqlite:///:memory:")
    Model.metadata.create_all(db.engine, tables=[Item.__table__])
    try:
        with Eloquent.transaction(db):
            item = Item.create(name="alpha")
            assert item.fillable_has_changes({"name": "beta"})
            assert item.fillable_patch({"name": "beta"}) == {"name": "beta"}
            assert item.fillable_compare({"name": "alpha"})
            assert item.name == "alpha"
            with pytest.raises(ValueError):
                item.assignment_diff({"id": 99})
    finally:
        db.dispose()
