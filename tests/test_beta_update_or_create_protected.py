from datetime import datetime, timezone

import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model, SoftDeletes


class BetaProtectedUpsertRecord(SoftDeletes, Model):
    __tablename__ = "beta_protected_upsert_record"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(unique=True)
    value: Mapped[str]


@pytest.fixture
def db():
    db = Database("sqlite://")
    BetaProtectedUpsertRecord.__table__.create(db.engine)
    try:
        yield db
    finally:
        db.dispose()


@pytest.mark.parametrize("values", [
    {"id": 42, "value": "new"},
    {"deleted_at": datetime.now(timezone.utc), "value": "new"},
])
def test_insert_rejects_protected_fields(db, values):
    model = BetaProtectedUpsertRecord
    with db.transaction() as session:
        with pytest.raises(ValueError, match="Protected fields"):
            model.update_or_create(session, {"name": "record"}, values,
                                   allowed=("id", "name", "value", "deleted_at"))
        assert not session.new
        assert model.query(session).with_trashed().count() == 0


def test_create_then_update_preserves_identity(db):
    model = BetaProtectedUpsertRecord
    with db.transaction() as session:
        record = model.update_or_create(session, {"id": 12}, {"name": "record", "value": "first"},
                                        allowed=("id", "name", "value"))
        updated = model.update_or_create(session, {"id": 12}, {"value": "second"},
                                         allowed=("id", "value"))
        assert updated is record
        assert updated.id == 12 and updated.value == "second"
        with pytest.raises(ValueError, match="Protected fields"):
            model.update_or_create(session, {"name": "record"}, {"id": 13},
                                   allowed=("name", "id"))
        assert updated.id == 12
