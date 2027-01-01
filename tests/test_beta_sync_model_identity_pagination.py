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
            window = query._new(query.statement.add_columns(BetaPageChild.id).distinct().order_by(BetaPageChild.id).limit(3))
            assert window.count_models() == 1
            assert query.count_models() == 3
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


def test_composite_identity_cursor_pagination():
    from sqlalchemy import Integer
    class BetaCursorItem(Model):
        __tablename__ = "beta_sync_cursor_item"
        group_id: Mapped[int] = mapped_column(Integer, primary_key=True)
        item_id: Mapped[int] = mapped_column(Integer, primary_key=True)

    db = Database("sqlite://")
    try:
        BetaCursorItem.__table__.create(db.engine)
        with db.transaction() as session:
            session.add_all([BetaCursorItem(group_id=g, item_id=i) for g, i in [(1, 1), (1, 2), (2, 1)]])
            session.flush()
            query = BetaCursorItem.query(session)
            first = query.cursor_page_models(per_page=2)
            assert [(r.group_id, r.item_id) for r in first["data"]] == [(1, 1), (1, 2)]
            assert first["next_cursor"] == (1, 2)
            second = query.cursor_page_models(after=first["next_cursor"], per_page=2)
            assert [(r.group_id, r.item_id) for r in second["data"]] == [(2, 1)]
            assert second["next_cursor"] is None
            resource = query.resource_cursor_page_models(per_page=2, fields=["group_id", "item_id"])
            assert resource["data"] == [{"group_id": 1, "item_id": 1}, {"group_id": 1, "item_id": 2}]
            assert resource["next_cursor"] == (1, 2)
            assert resource["has_more"] is True
            bounded = query.cursor_page_models(after=(1, 1), before=(2, 1), per_page=2)
            assert [(r.group_id, r.item_id) for r in bounded["data"]] == [(1, 2)]
            assert bounded["next_cursor"] is None
            assert query.resource_cursor_page_models(before=(1, 1), fields=["group_id"])["data"] == []
            reverse = query.resource_cursor_page_models(per_page=2, fields=["group_id", "item_id"], descending=True)
            assert reverse["data"] == [{"group_id": 2, "item_id": 1}, {"group_id": 1, "item_id": 2}]
            assert reverse["next_cursor"] == (1, 2)
            tail = query.cursor_page_models(before=reverse["next_cursor"], descending=True)
            assert [(r.group_id, r.item_id) for r in tail["data"]] == [(1, 1)]
    finally:
        db.engine.dispose()
