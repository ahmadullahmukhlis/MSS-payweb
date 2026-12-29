import asyncio
from datetime import date, datetime

import pytest
from sqlalchemy import ForeignKey
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import Mapped, mapped_column, relationship

from pyweb.database import Model, SoftDeletes


class BetaAsyncMatchParent(Model):
    __tablename__ = "beta_async_match_parent"
    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime]
    children: Mapped[list["BetaAsyncMatchChild"]] = relationship()


class BetaAsyncMatchChild(SoftDeletes, Model):
    __tablename__ = "beta_async_match_child"
    id: Mapped[int] = mapped_column(primary_key=True)
    parent_id: Mapped[int] = mapped_column(ForeignKey("beta_async_match_parent.id"))
    visible: Mapped[bool]
    __query_scopes__ = (lambda model, session: model.visible.is_(True),)


def test_matching_relationship_load_and_maximum_calendar_date():
    async def run():
        engine = create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as conn:
                await conn.run_sync(lambda sync: Model.metadata.create_all(
                    sync, tables=[BetaAsyncMatchParent.__table__, BetaAsyncMatchChild.__table__]))
            factory = async_sessionmaker(engine, expire_on_commit=False)
            async with factory.begin() as session:
                p = BetaAsyncMatchParent(id=1, created_at=datetime.max)
                q = BetaAsyncMatchParent(id=2, created_at=datetime(2026, 1, 1))
                session.add_all([p, q])
                await session.flush()
                session.add_all([
                    BetaAsyncMatchChild(id=1, parent_id=1, visible=True),
                    BetaAsyncMatchChild(id=2, parent_id=1, visible=False),
                    BetaAsyncMatchChild(id=3, parent_id=1, visible=True, deleted_at=datetime(2026, 1, 1)),
                    BetaAsyncMatchChild(id=4, parent_id=2, visible=False),
                ])
            async with factory() as session:
                query = BetaAsyncMatchParent.async_query(session)
                rows = await query.with_where_has("children").all()
                assert [p.id for p in rows] == [1]
                assert [c.id for c in rows[0].children] == [1]
                rows = await query.with_where_has("children", include_deleted=True).all()
                assert sorted(c.id for c in rows[0].children) == [1, 3]
                assert [p.id for p in await query.where_date("created_at", date.max).all()] == [1]
                with pytest.raises(ValueError):
                    query.with_related("children", "children")
        finally:
            await engine.dispose()
    asyncio.run(run())
