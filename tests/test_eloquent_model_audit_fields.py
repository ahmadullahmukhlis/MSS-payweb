from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel

class Item(EloquentModel):
    __tablename__ = "eloquent_model_audit_fields_h"
    __fillable__ = ("name",)
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]

def test_integration():
    db = Database("sqlite:///:memory:")
    Model.metadata.create_all(db.engine, tables=[Item.__table__])
    try:
        with Eloquent.transaction(db):
            item = Item.create(name="alpha")
            assert item.audit_field_values(["name"]) == {"name": "alpha"}
            item.name = "beta"
            assert item.field_changes(allowed=["name"])["name"]["current"] == "beta"
            assert item.audit_change_fields(["name"]) == ("name",)
    finally:
        db.dispose()
