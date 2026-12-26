import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel

class Item(EloquentModel):
    __tablename__ = "eloquent_lazy_loading_controls_i"
    __fillable__ = ("name",)
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]

def test_integration():
    db = Database("sqlite:///:memory:")
    Model.metadata.create_all(db.engine, tables=[Item.__table__])
    with Eloquent.transaction(db) as session:
        item = Item.create(name="first")
        with Item.monitor_lazy_loading() as report:
            assert Item.find(item.id) is item
        assert report.snapshot()["lazy_loads"] == 0
        with pytest.raises(ValueError):
            item.relationship_loaded("unknown")
        from pyweb.orm_lazy_load_guard import LazyLoadViolation
        session.expire(item, ["name"])
        with Item.prevent_column_refresh():
            with pytest.raises(LazyLoadViolation):
                _ = item.name
        assert item.name == "first"
    db.dispose()
