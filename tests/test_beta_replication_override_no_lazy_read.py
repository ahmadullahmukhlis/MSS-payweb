from sqlalchemy import select
from sqlalchemy.orm import Mapped, mapped_column, load_only
from pyweb.database import Database, Model
from pyweb.model_lifecycle import replicate


class BetaDeferredReplica(Model):
    __tablename__ = "beta_deferred_replica"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    note: Mapped[str]


def test_replication_does_not_load_overridden_deferred_columns():
    db = Database("sqlite://")
    model = BetaDeferredReplica
    model.__table__.create(db.engine)
    try:
        with db.transaction() as session:
            model.create(session, id=1, name="original", note="old")
        with db.transaction() as session:
            original = session.scalars(select(model).options(load_only(model.name, raiseload=True))).one()
            copied = replicate(original, allowed=["name", "note"], overrides={"note": "new"})
            assert copied.name == "original"
            assert copied.note == "new"
            assert copied.id is None
    finally:
        db.dispose()
