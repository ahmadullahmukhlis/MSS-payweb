import pytest
from sqlalchemy import JSON, select, literal, false
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model


class BetaSyncPluckRecord(Model):
    __tablename__ = "beta_sync_pluck_record"
    id: Mapped[int] = mapped_column(primary_key=True)
    payload: Mapped[list] = mapped_column(JSON)


def test_pluck_map_preserves_sources_and_rejects_unhashable_keys():
    db = Database("sqlite://")
    model = BetaSyncPluckRecord
    model.__table__.create(db.engine)
    try:
        with db.transaction() as session:
            model.create(session, id=1, payload=[1])
            query = model.query(session)
            assert query.pluck_map("payload", "id") == {1: [1]}
            with pytest.raises(ValueError, match="Unhashable projection key"):
                query.pluck_map("id", "payload")
            empty = select(literal(1).label("flag")).where(false()).subquery()
            scoped = query._new(query.statement.add_columns(empty.c.flag))
            assert scoped.pluck_map("payload", "id") == {}
            assert query.pluck_map("payload", "id") == {1: [1]}
    finally:
        db.dispose()
