from sqlalchemy import text
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model


class BetaSequenceItem(Model):
    __tablename__ = "beta_sequence_flush_item"
    id: Mapped[int] = mapped_column(primary_key=True)


def test_sequence_flushes_pending_models_before_core_reads():
    db = Database("sqlite://")
    try:
        BetaSequenceItem.__table__.create(db.engine)
        def insert(session):
            session.add(BetaSequenceItem(id=1))
        def count(session):
            return session.scalar(text("SELECT COUNT(*) FROM beta_sequence_flush_item"))
        assert db.run_sequence([insert, count]) == (None, 1)
    finally:
        db.engine.dispose()
