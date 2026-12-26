from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel

class Item(EloquentModel):
    __tablename__ = "eloquent_keyset_model_pages_h"
    __fillable__ = ("name",)
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]

def test_integration():
    db = Database("sqlite:///:memory:")
    Model.metadata.create_all(db.engine, tables=[Item.__table__])
    try:
        with Eloquent.transaction(db):
            item = Item.create(name="alpha")
            assert Item.keyset_attribute() == "id"
            page = Item.keyset_page(size=2)
            assert page["rows"] == [item]
            assert page["exhausted"]
            assert Item.keyset_resume(Item.keyset_checkpoint(page))["rows"] == []
    finally:
        db.dispose()
