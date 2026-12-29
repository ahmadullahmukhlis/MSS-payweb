import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model


class BetaCompositeMutationRecord(Model):
    __tablename__ = "beta_composite_mutation_record"
    tenant: Mapped[int] = mapped_column(primary_key=True)
    identifier: Mapped[int] = mapped_column(primary_key=True)
    value: Mapped[int]


def test_composite_mutations_enforce_total_identity_parameter_budget():
    db = Database("sqlite://")
    model = BetaCompositeMutationRecord
    model.__table__.create(db.engine)
    try:
        with db.transaction() as session:
            session.add_all([model(tenant=1, identifier=i, value=0) for i in range(251)])
            session.flush()
            query = model.query(session)
            with pytest.raises(ValueError, match="identity parameter budget"):
                query.bulk_update({"value": 1}, allowed=["value"])
            with pytest.raises(ValueError, match="identity parameter budget"):
                query.bulk_delete()
            assert query.where("value", 0).count() == 251
            subset = query.filter(model.identifier < 250)
            assert subset.bulk_update({"value": 2}, allowed=["value"]) == 250
            assert query.where("value", 2).count() == 250
    finally:
        db.dispose()
