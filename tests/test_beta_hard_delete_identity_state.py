from sqlalchemy import inspect
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model


class BetaHardDeleteRecord(Model):
    __tablename__ = "beta_hard_delete_record"
    tenant: Mapped[int] = mapped_column(primary_key=True)
    id: Mapped[int] = mapped_column(primary_key=True)


def test_bulk_hard_delete_removes_loaded_identity_from_session():
    db = Database("sqlite://")
    model = BetaHardDeleteRecord
    model.__table__.create(db.engine)
    try:
        with db.transaction() as session:
            removed = model(tenant=1,id=1)
            retained = model(tenant=2,id=1)
            session.add_all([removed,retained])
            session.flush()
            assert model.query(session).filter(model.tenant==1).bulk_delete(force=True)==1
            assert inspect(removed).deleted
            assert session.get(model,(1,1)) is None
            assert session.get(model,(2,1)) is retained
    finally:
        db.dispose()
