from sqlalchemy import select, literal, false, true
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model


class BetaProjectionFromRecord(Model):
    __tablename__ = "beta_projection_from_record"
    id: Mapped[int] = mapped_column(primary_key=True)
    amount: Mapped[int]


def test_projection_keeps_implicit_from_sources():
    db = Database("sqlite://")
    model = BetaProjectionFromRecord
    model.__table__.create(db.engine)
    try:
        with db.transaction() as session:
            model.create(session, id=1, amount=5)
            source = select(literal(1).label("flag")).where(false()).subquery()
            query = model.query(session)
            # The implicit FROM source has no rows, so all projections are empty.
            query = query._new(query.statement.add_columns(source.c.flag))
            assert query.value("amount") is None
            assert query.sum("amount") is None
            assert query.count_non_null("amount") == 0
            assert model.query(session).sum("amount") == 5
    finally:
        db.dispose()
