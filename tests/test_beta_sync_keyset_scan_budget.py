import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model


class BetaSyncScanItem(Model):
    __tablename__ = "beta_sync_scan_item"
    id: Mapped[int] = mapped_column(primary_key=True)


def test_sync_chunk_budget():
    db = Database("sqlite://")
    try:
        BetaSyncScanItem.__table__.create(db.engine)
        with db.transaction() as session:
            session.add_all([BetaSyncScanItem(id=i) for i in (1, 2, 3)])
        with db.transaction() as session:
            query = BetaSyncScanItem.query(session)
            assert [r.id for r in query.lazy(size=2, maximum=3)] == [1, 2, 3]
            with pytest.raises(ValueError, match="Row budget exceeded"):
                list(query.chunks(size=2, maximum=2))
    finally:
        db.engine.dispose()
