from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model


class BetaPageParent(Model):
    __tablename__ = "beta_page_parent"
    id: Mapped[int] = mapped_column(primary_key=True)


class BetaPageChild(Model):
    __tablename__ = "beta_page_child"
    id: Mapped[int] = mapped_column(primary_key=True)
    parent_id: Mapped[int] = mapped_column(ForeignKey("beta_page_parent.id"))


def test_model_pagination_ignores_join_multiplicity():
    db = Database("sqlite://")
    try:
        BetaPageParent.__table__.create(db.engine)
        BetaPageChild.__table__.create(db.engine)
        with db.transaction() as session:
            session.add_all([BetaPageParent(id=i) for i in (1, 2, 3)])
            session.flush()
            session.add_all([BetaPageChild(parent_id=i) for i in (1, 1, 1, 2, 3, 3)])
            session.flush()
            query = BetaPageParent.query(session)
            query = query._new(query.statement.join(BetaPageChild))
            first = query.page_models(1, 2)
            second = query.page_models(2, 2)
            assert [row.id for row in first["data"]] == [1, 2]
            assert first["has_more"] is True
            assert [row.id for row in second["data"]] == [3]
            assert second["has_more"] is False
            assert query.page_models(3, 2)["data"] == []
            resource = query.resource_page_models(1, 2, fields=["id"])
            assert resource["data"] == [{"id": 1}, {"id": 2}]
            assert resource["total"] == 3
            assert resource["last_page"] == 2
            assert resource["has_more"] is True
    finally:
        db.engine.dispose()
