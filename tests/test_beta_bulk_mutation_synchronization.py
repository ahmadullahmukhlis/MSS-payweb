from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model


class BetaBulkSyncRecord(Model):
    __tablename__="beta_bulk_sync_record"
    tenant:Mapped[int]=mapped_column(primary_key=True)
    id:Mapped[int]=mapped_column(primary_key=True)
    amount:Mapped[int]


def test_bulk_composite_mutation_refreshes_loaded_records():
    db=Database("sqlite://")
    model=BetaBulkSyncRecord
    model.__table__.create(db.engine)
    try:
        with db.transaction() as session:
            record=model(tenant=1,id=1,amount=2)
            other=model(tenant=2,id=1,amount=5)
            session.add_all([record,other])
            session.flush()
            query=model.query(session).filter(model.tenant==1)
            assert query.bulk_update({"amount":9},allowed=["amount"])==1
            assert record.amount==9
            assert other.amount==5
            assert query.bulk_delete(force=True)==1
            assert model.query(session).count()==1
            assert other.amount==5
    finally:
        db.dispose()
