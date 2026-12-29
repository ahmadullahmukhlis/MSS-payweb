from decimal import Decimal
import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model


class BetaAdjustmentRecord(Model):
    __tablename__ = "beta_adjustment_record"
    id: Mapped[int] = mapped_column(primary_key=True)
    amount: Mapped[int]


def test_invalid_adjustments_do_not_modify_records():
    db = Database("sqlite://")
    model = BetaAdjustmentRecord
    model.__table__.create(db.engine)
    try:
        with db.transaction() as session:
            session.add(model(id=1, amount=10))
            session.flush()
            query=model.query(session)
            for invalid in (True, 10**1000, float("inf"), Decimal("sNaN"), Decimal("NaN")):
                for method in (query.increment, query.decrement):
                    with pytest.raises(ValueError, match="Invalid adjustment"):
                        method("amount", invalid, allowed=["amount"])
            assert query.first().amount == 10
            assert query.increment("amount", 2, allowed=["amount"]) == 1
            assert query.decrement("amount", 3, allowed=["amount"]) == 1
            assert query.first().amount == 9
    finally:
        db.dispose()
