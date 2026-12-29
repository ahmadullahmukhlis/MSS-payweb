import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.orm_tools import upsert


class BetaUpsertInventoryRecord(Model):
    __tablename__ = "beta_upsert_inventory_record"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]


def test_native_upsert_rejects_invalid_fields_before_mutation():
    db = Database("sqlite://")
    model = BetaUpsertInventoryRecord
    model.__table__.create(db.engine)
    try:
        with db.transaction() as session:
            model.create(session, id=1, name="original")
            for invalid in (None, 42, "name", {"name": False}):
                with pytest.raises(ValueError, match="Expected update field selection"):
                    upsert(session, model, [{"id": 1, "name": "changed"}], update_fields=invalid)
            with pytest.raises(ValueError, match="Invalid primary key values"):
                upsert(session, model, [{"id": [], "name": "changed"}], update_fields=["name"])
            assert model.find(session, 1).name == "original"
            upsert(session, model, [{"id": 1, "name": "changed"}], update_fields=iter(["name"]))
            assert model.find(session, 1).name == "changed"
    finally:
        db.dispose()
