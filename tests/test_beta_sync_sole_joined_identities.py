import pytest
from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model, Query


class BetaSoleParent(Model):
    __tablename__ = "beta_sole_parent"
    id: Mapped[int] = mapped_column(primary_key=True)


class BetaSoleChild(Model):
    __tablename__ = "beta_sole_child"
    id: Mapped[int] = mapped_column(primary_key=True)
    parent_id: Mapped[int] = mapped_column(ForeignKey("beta_sole_parent.id"))


def test_joined_duplicates_do_not_hide_multiple_models():
    db = Database("sqlite://")
    BetaSoleParent.__table__.create(db.engine)
    BetaSoleChild.__table__.create(db.engine)
    try:
        with db.transaction() as session:
            session.add_all([BetaSoleParent(id=1), BetaSoleParent(id=2)])
            session.flush()
            session.add_all([BetaSoleChild(id=i, parent_id=1 if i < 4 else 2) for i in range(1, 5)])
            session.flush()
            query = BetaSoleParent.query(session)
            joined = query._new(query.statement.join(BetaSoleChild).order_by(BetaSoleParent.id))
            with pytest.raises(LookupError, match="Expected exactly one model"):
                joined.sole()
            assert joined.where("id", 1).sole().id == 1
    finally:
        db.engine.dispose()
