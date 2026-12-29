import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model


class BetaSyncCompositeRecord(Model):
    __tablename__ = "beta_sync_composite_record"
    tenant: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[int] = mapped_column(primary_key=True)


def test_sync_composite_keys_accept_lists_and_bound_total_parameters():
    db = Database("sqlite://")
    model = BetaSyncCompositeRecord
    model.__table__.create(db.engine)
    try:
        with db.transaction() as session:
            model.create(session, tenant=1, key=2)
            model.create(session, tenant=1, key=3)
            query = model.query(session)
            assert model.find(session, [1, 2]).key == 2
            assert query.where_keys([[1, 2], (1, 3)]).count() == 2
            assert query.where_keys_not([[1, 2]]).first().key == 3
            assert query.where_key_not([1, 3]).first().key == 2
            for method in (query.where_keys, query.where_keys_not):
                with pytest.raises(ValueError, match="parameter budget"):
                    method([(1, n) for n in range(251)])
            with pytest.raises(ValueError):
                query.where_key([1, None])
    finally:
        db.dispose()
