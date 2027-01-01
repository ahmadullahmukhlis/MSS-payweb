import asyncio
from sqlalchemy import ForeignKey, select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Model
from pyweb.orm_async_query import AsyncQuery


class BetaAsyncPageParent(Model):
    __tablename__ = "beta_async_page_parent"
    id: Mapped[int] = mapped_column(primary_key=True)


class BetaAsyncPageChild(Model):
    __tablename__ = "beta_async_page_child"
    id: Mapped[int] = mapped_column(primary_key=True)
    parent_id: Mapped[int] = mapped_column(ForeignKey("beta_async_page_parent.id"))


def test_async_model_pagination_ignores_join_multiplicity():
    async def exercise():
        engine = create_async_engine("sqlite+aiosqlite://")
        factory = async_sessionmaker(engine, expire_on_commit=False)
        try:
            async with engine.begin() as connection:
                await connection.run_sync(BetaAsyncPageParent.__table__.create)
                await connection.run_sync(BetaAsyncPageChild.__table__.create)
            async with factory.begin() as session:
                session.add_all([BetaAsyncPageParent(id=i) for i in (1, 2, 3)])
                await session.flush()
                session.add_all([BetaAsyncPageChild(parent_id=i) for i in (1, 1, 1, 2, 3, 3)])
            async with factory.begin() as session:
                query = AsyncQuery(BetaAsyncPageParent, session, select(BetaAsyncPageParent).join(BetaAsyncPageChild))
                window = query._new(query.statement.add_columns(BetaAsyncPageChild.id).distinct().order_by(BetaAsyncPageChild.id).limit(3))
                assert await window.count_models() == 1
                assert await query.count_models() == 3
                first = await query.page_models(1, 2)
                second = await query.page_models(2, 2)
                assert [row.id for row in first["items"]] == [1, 2]
                assert first["has_more"] is True
                assert [row.id for row in second["items"]] == [3]
                assert second["has_more"] is False
                assert (await query.page_models(3, 2))["items"] == []
                resource = await query.resource_page_models(1, 2, fields=["id"])
                assert resource["data"] == [{"id": 1}, {"id": 2}]
                assert resource["total"] == 3
                assert resource["last_page"] == 2
                assert resource["has_more"] is True
        finally:
            await engine.dispose()
    asyncio.run(exercise())


def test_async_composite_identity_cursor_pagination():
    class BetaAsyncCursorItem(Model):
        __tablename__ = "beta_async_cursor_item"
        group_id: Mapped[int] = mapped_column(primary_key=True)
        item_id: Mapped[int] = mapped_column(primary_key=True)

    async def exercise():
        engine = create_async_engine("sqlite+aiosqlite://")
        factory = async_sessionmaker(engine, expire_on_commit=False)
        try:
            async with engine.begin() as conn:
                await conn.run_sync(BetaAsyncCursorItem.__table__.create)
            async with factory.begin() as session:
                session.add_all([BetaAsyncCursorItem(group_id=g, item_id=i) for g, i in [(1, 1), (1, 2), (2, 1)]])
            async with factory.begin() as session:
                query = AsyncQuery(BetaAsyncCursorItem, session)
                first = await query.cursor_page_models(size=2)
                assert [(r.group_id, r.item_id) for r in first["items"]] == [(1, 1), (1, 2)]
                assert first["next_cursor"] == (1, 2)
                second = await query.cursor_page_models(after=first["next_cursor"], size=2)
                assert [(r.group_id, r.item_id) for r in second["items"]] == [(2, 1)]
                assert second["next_cursor"] is None
                resource = await query.resource_cursor_page_models(per_page=2, fields=["group_id", "item_id"])
                assert resource["data"] == [{"group_id": 1, "item_id": 1}, {"group_id": 1, "item_id": 2}]
                assert resource["next_cursor"] == (1, 2)
                assert resource["has_more"] is True
                bounded = await query.cursor_page_models(after=(1, 1), before=(2, 1), size=2)
                assert [(r.group_id, r.item_id) for r in bounded["items"]] == [(1, 2)]
                assert bounded["next_cursor"] is None
                empty = await query.resource_cursor_page_models(before=(1, 1), fields=["group_id"])
                assert empty["data"] == []
                reverse = await query.resource_cursor_page_models(per_page=2, fields=["group_id", "item_id"], descending=True)
                assert reverse["data"] == [{"group_id": 2, "item_id": 1}, {"group_id": 1, "item_id": 2}]
                assert reverse["next_cursor"] == (1, 2)
                tail = await query.cursor_page_models(before=reverse["next_cursor"], descending=True)
                assert [(r.group_id, r.item_id) for r in tail["items"]] == [(1, 1)]
        finally:
            await engine.dispose()
    asyncio.run(exercise())
