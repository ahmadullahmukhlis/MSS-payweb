from sqlalchemy import event
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model


class BetaAggregateOrderRecord(Model):
    __tablename__ = "beta_aggregate_order_record"
    id: Mapped[int] = mapped_column(primary_key=True)
    value: Mapped[int]


def test_aggregate_order_removed_only_when_unwindowed():
    db = Database("sqlite://")
    model = BetaAggregateOrderRecord
    model.__table__.create(db.engine)
    statements = []
    def capture(conn, cursor, statement, params, context, executemany):
        statements.append(statement.upper())
    try:
        with db.transaction() as session:
            model.create(session, id=1, value=4)
            model.create(session, id=2, value=7)
            query = model.query(session).reorder("id", descending=True)
            event.listen(db.engine, "before_cursor_execute", capture)
            try:
                assert query.sum("value") == 11
                assert "ORDER BY" not in statements[-1]
                assert query.count_distinct_rows(["value"]) == 2
                assert "ORDER BY" not in statements[-1]
                assert query.limit(1).sum("value") == 7
                assert "ORDER BY" in statements[-1]
                assert query.limit(1).count_distinct_rows(["value"]) == 1
                assert "ORDER BY" in statements[-1]
            finally:
                event.remove(db.engine, "before_cursor_execute", capture)
    finally:
        db.dispose()
