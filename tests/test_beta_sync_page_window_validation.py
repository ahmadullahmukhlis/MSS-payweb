import pytest
from sqlalchemy import event
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model


class BetaPageWindowRecord(Model):
    __tablename__ = "beta_page_window_record"
    id: Mapped[int] = mapped_column(primary_key=True)


def test_page_rejects_conflicting_windows_and_count_keeps_order():
    db = Database("sqlite://")
    model = BetaPageWindowRecord
    model.__table__.create(db.engine)
    statements = []
    def capture(conn, cursor, statement, params, context, executemany):
        statements.append(statement.upper())
    try:
        with db.transaction() as session:
            for key in range(1, 4):
                model.create(session, id=key)
            query = model.query(session).reorder("id", descending=True)
            for window in (query.limit(1), query.offset(1)):
                with pytest.raises(ValueError, match="unwindowed"):
                    window.page()
            event.listen(db.engine, "before_cursor_execute", capture)
            try:
                assert query.count() == 3
                assert "ORDER BY" not in statements[-1]
                assert query.limit(1).count() == 1
                assert "ORDER BY" in statements[-1]
            finally:
                event.remove(db.engine, "before_cursor_execute", capture)
            assert [row.id for row in query.paginate(2, 1)] == [2]
    finally:
        db.dispose()
