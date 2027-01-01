from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model


class BetaPaginateIdentity(Model):
    __tablename__ = "beta_paginate_identity"
    id: Mapped[int] = mapped_column(primary_key=True)


def test_distinct_pagination_metadata():
    db = Database("sqlite://")
    try:
        BetaPaginateIdentity.__table__.create(db.engine)
        with db.transaction() as session:
            session.add_all([BetaPaginateIdentity(id=i) for i in (1, 2, 3)])
        with db.transaction() as session:
            query = BetaPaginateIdentity.query(session)
            result = query.paginate_models(per_page=2, descending=True)
            assert [row.id for row in result["data"]] == [3, 2]
            assert result["total"] == 3
            assert result["last_page"] == 2
            assert result["has_more"] is True
            assert query.resource_page_models(page=2, per_page=2, fields=["id"], descending=True)["data"] == [{"id": 1}]
    finally:
        db.engine.dispose()
