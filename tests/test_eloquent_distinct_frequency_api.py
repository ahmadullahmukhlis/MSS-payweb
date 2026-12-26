import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel

class Item(EloquentModel):
    __tablename__ = "eloquent_distinct_frequency_api_l"
    __fillable__ = ("name",)
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]

def test_integration():
    db = Database("sqlite:///:memory:")
    Model.metadata.create_all(db.engine, tables=[Item.__table__])
    try:
        with Eloquent.transaction(db):
            Item.create(name="alpha")
            Item.create(name="alpha")
            Item.create(name="beta")
            assert Item.distinct_count_by(["name"]) == 2
            assert Item.distinct_has_duplicates(["name"])
            assert Item.duplicate_groups(["name"])[0]["count"] == 2
            assert Item.distinct_frequency_total(["name"]) == 3
            with pytest.raises(ValueError):
                Item.distinct_require_unique(["name"])
    finally:
        db.dispose()
