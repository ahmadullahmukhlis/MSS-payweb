import pytest
from sqlalchemy import bindparam
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model


class BetaFirstWindowRecord(Model):
    __tablename__ = "beta_first_window_record"
    id: Mapped[int] = mapped_column(primary_key=True)


def test_first_preserves_window_policy():
    db = Database("sqlite://")
    model = BetaFirstWindowRecord
    model.__table__.create(db.engine)
    try:
        with db.transaction() as session:
            session.add_all([model(id=1), model(id=2)])
            session.flush()
            query = model.query(session).reorder("id")
            assert query.limit(0).first() is None
            assert query.offset(1).first().id == 2
            for statement, message in (
                (query.statement.fetch(1), "FETCH clause unsupported"),
                (query.statement.limit(bindparam("window")), "Expected static query limit"),
            ):
                with pytest.raises(ValueError, match=message):
                    query._new(statement).first()
    finally:
        db.dispose()
