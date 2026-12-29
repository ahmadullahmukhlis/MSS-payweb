from sqlalchemy import select, literal, false
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model


class BetaScalarPluckRecord(Model):
    __tablename__ = "beta_scalar_pluck_record"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]


def test_pluck_preserves_implicit_sources_and_row_window():
    db = Database("sqlite://")
    model = BetaScalarPluckRecord
    model.__table__.create(db.engine)
    try:
        with db.transaction() as session:
            model.create(session, id=1, name="first")
            model.create(session, id=2, name="second")
            query = model.query(session).reorder("id")
            assert query.pluck("name") == ["first", "second"]
            assert query.limit(1).pluck("name") == ["first"]
            source = select(literal(1).label("flag")).where(false()).subquery()
            scoped = query._new(query.statement.add_columns(source.c.flag))
            assert scoped.pluck("name") == []
            assert query.pluck("name") == ["first", "second"]
    finally:
        db.dispose()
