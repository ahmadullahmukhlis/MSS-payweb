import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model


class BetaMembershipValueRecord(Model):
    __tablename__ = "beta_membership_value_record"
    id: Mapped[int] = mapped_column(primary_key=True)


def test_membership_value_validation_and_empty_selection():
    db = Database("sqlite://")
    model = BetaMembershipValueRecord
    model.__table__.create(db.engine)
    try:
        with db.transaction() as session:
            session.add_all([model(id=1), model(id=2)])
            session.flush()
            query = model.query(session).reorder("id")
            for invalid in (None, "1", [None], [1]*1001):
                with pytest.raises(ValueError, match="Invalid membership values"):
                    query.where_in("id", invalid)
            assert [row.id for row in query.where_in("id", (2,)).get()] == [2]
            assert query.where_in("id", []).get() == []
            assert query.count() == 2
    finally:
        db.dispose()
