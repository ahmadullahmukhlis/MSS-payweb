import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model


class BetaMembershipExclusionRecord(Model):
    __tablename__ = "beta_membership_exclusion_record"
    id: Mapped[int] = mapped_column(primary_key=True)


def test_membership_exclusions_validate_values_and_preserve_empty_semantics():
    db = Database("sqlite://")
    model = BetaMembershipExclusionRecord
    model.__table__.create(db.engine)
    try:
        with db.transaction() as session:
            session.add_all([model(id=1), model(id=2)])
            session.flush()
            query = model.query(session).reorder("id")
            for invalid in (None, "1", [None], [1]*1001):
                with pytest.raises(ValueError, match="Invalid membership values"):
                    query.where_not_in("id", invalid)
            assert [row.id for row in query.where_not_in("id", [1]).get()] == [2]
            assert [row.id for row in query.where_not_in("id", []).get()] == [1, 2]
    finally:
        db.dispose()
