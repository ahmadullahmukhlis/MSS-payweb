from pyweb.database import Database, Model
from sqlalchemy.orm import Mapped, mapped_column


class BetaCursorBoundary(Model):
    __tablename__ = "beta_sync_cursor_boundary"
    id: Mapped[int] = mapped_column(primary_key=True)


def test_cursor_progress_when_hydration_returns_no_rows(monkeypatch):
    db = Database("sqlite://")
    try:
        BetaCursorBoundary.__table__.create(db.engine)
        with db.transaction() as session:
            session.add_all([BetaCursorBoundary(id=i) for i in (1, 2, 3)])
        with db.transaction() as session:
            query = BetaCursorBoundary.query(session)
            class Empty:
                def unique(self):
                    return self
                def all(self):
                    return []
                def close(self):
                    pass
            monkeypatch.setattr(session, "scalars", lambda *args, **kwargs: Empty())
            result = query.cursor_page_models(per_page=2)
            assert result["data"] == []
            assert result["has_more"] is True
            assert result["next_cursor"] == (2,)
    finally:
        db.engine.dispose()
