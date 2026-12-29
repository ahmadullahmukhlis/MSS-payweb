import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model


class BetaFindManyRecord(Model):
    __tablename__ = "beta_find_many_record"
    id: Mapped[int] = mapped_column(primary_key=True)


def test_find_many_accepts_scalar_and_single_component_identities():
    db = Database("sqlite://")
    model = BetaFindManyRecord
    model.__table__.create(db.engine)
    try:
        with db.transaction() as session:
            for key in (1, 2, 3):
                model.create(session, id=key)
            query = model.query(session)
            assert {row.id for row in query.find_many([1, [2], (3,)])} == {1, 2, 3}
            assert query.find_many([]) == []
            for bad in ([[1, 2]], [[None]], [None]):
                with pytest.raises(ValueError):
                    query.find_many(bad)
    finally:
        db.dispose()
