from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel

class Item(EloquentModel):
    __tablename__ = "eloquent_composite_key_reads_h"
    __fillable__ = ("name",)
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]

def test_integration():
    db = Database("sqlite:///:memory:")
    Model.metadata.create_all(db.engine, tables=[Item.__table__])
    try:
        with Eloquent.transaction(db):
            item = Item.create(name="alpha")
            assert Item.identity_for_model().fields == ("id",)
            assert item.identity_model_key() == (item.id,)
            assert Item.identity_select_one({"id": item.id}) is item
            assert Item.identity_select_one({"id": 999}) is None
            assert Item.identity_require_one({"id": item.id}) is item
    finally:
        db.dispose()
