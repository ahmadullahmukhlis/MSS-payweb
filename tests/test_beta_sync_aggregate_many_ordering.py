from sqlalchemy import event
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model


class BetaNamedMetricRecord(Model):
    __tablename__ = "beta_named_metric_record"
    id: Mapped[int] = mapped_column(primary_key=True)
    amount: Mapped[int]


def test_named_metrics_remove_order_only_when_unwindowed():
    db = Database("sqlite://")
    model = BetaNamedMetricRecord
    model.__table__.create(db.engine)
    statements = []
    def capture(conn, cursor, statement, params, context, executemany):
        statements.append(statement.upper())
    try:
        with db.transaction() as session:
            session.add_all([model(id=1, amount=2), model(id=2, amount=7)])
            session.flush()
            query = model.query(session).reorder("id", descending=True)
            metrics = {"total": ("amount", "sum"), "count": ("id", "count")}
            event.listen(db.engine, "before_cursor_execute", capture)
            try:
                assert query.aggregate_many(metrics) == {"total": 9, "count": 2}
                assert "ORDER BY" not in statements[-1]
                assert query.limit(1).aggregate_many(metrics) == {"total": 7, "count": 1}
                assert "ORDER BY" in statements[-1]
            finally:
                event.remove(db.engine, "before_cursor_execute", capture)
    finally:
        db.dispose()
