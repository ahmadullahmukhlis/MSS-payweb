from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model


class BetaStablePageRecord(Model):
    __tablename__ = "beta_stable_page_record"
    id: Mapped[int] = mapped_column(primary_key=True)
    priority: Mapped[int]


def test_pagination_preserves_order_and_appends_identity():
    db = Database("sqlite://")
    model = BetaStablePageRecord
    model.__table__.create(db.engine)
    try:
        with db.transaction() as session:
            for key, priority in [(3, 2), (1, 1), (4, 2), (2, 1)]:
                model.create(session, id=key, priority=priority)
            query = model.query(session)
            assert [row.id for row in query.paginate(1, 2)] == [1, 2]
            ordered = query.reorder("priority", descending=True)
            assert [row.id for row in ordered.paginate(1, 2)] == [3, 4]
            assert [row.id for row in ordered.paginate(2, 2)] == [1, 2]
            assert ordered.page(2, 2)["total"] == 4
            assert not query.statement._order_by_clauses
    finally:
        db.dispose()
