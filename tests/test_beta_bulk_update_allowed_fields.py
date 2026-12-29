import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.query_extensions import bulk_update


class BetaBulkAllowedRecord(Model):
    __tablename__ = "beta_bulk_allowed_record"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]


def test_bulk_update_rejects_malformed_allowlists():
    db = Database("sqlite://")
    model = BetaBulkAllowedRecord
    model.__table__.create(db.engine)
    try:
        with db.transaction() as session:
            model.create(session, id=1, name="original")
            query = model.query(session).where_key(1)
            for invalid in ("name", {"name": False}, None, [[]], ["name"] * 101):
                with pytest.raises(ValueError, match="Invalid allowed fields"):
                    bulk_update(query, {"name": "changed"}, allowed=invalid)
            assert query.first().name == "original"
            assert bulk_update(query, {"name": "changed"}, allowed=(key for key in ["name"])) == 1
            assert query.first().name == "changed"
            with pytest.raises(ValueError, match="Protected update fields"):
                bulk_update(query, {"id": 2}, allowed=["id"])
    finally:
        db.dispose()
