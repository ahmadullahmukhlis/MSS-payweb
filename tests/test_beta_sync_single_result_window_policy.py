import pytest
from sqlalchemy import bindparam
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model


class BetaSingleWindowRecord(Model):
    __tablename__ = "beta_single_window_record"
    id: Mapped[int] = mapped_column(primary_key=True)


def test_single_result_helpers_respect_static_windows():
    db = Database("sqlite://")
    model = BetaSingleWindowRecord
    model.__table__.create(db.engine)
    try:
        with db.transaction() as session:
            session.add_all([model(id=1), model(id=2)])
            session.flush()
            query = model.query(session).reorder("id")
            assert query.limit(1).sole().id == 1
            assert query.limit(0).value("id") is None
            with pytest.raises(LookupError):
                query.sole()
            for statement, message in (
                (query.statement.fetch(1), "FETCH clause unsupported"),
                (query.statement.limit(bindparam("window")), "Expected static query limit"),
            ):
                windowed = query._new(statement)
                with pytest.raises(ValueError, match=message):
                    windowed.sole()
                with pytest.raises(ValueError, match=message):
                    windowed.value("id")
    finally:
        db.dispose()
