import asyncio
from datetime import datetime,timezone
import pytest
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.ext.asyncio import AsyncSession,create_async_engine
from pyweb.database import Model,SoftDeletes
from pyweb.orm_async_query import AsyncQuery

class Item(Model,SoftDeletes):
    __tablename__="async_deleted_scope_items"
    id:Mapped[int]=mapped_column(primary_key=True)

def test_async_deletion_scopes():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as conn:await conn.run_sync(Item.__table__.create)
            async with AsyncSession(engine) as session,session.begin():
                session.add_all([Item(id=1),Item(id=2,deleted_at=datetime.now(timezone.utc))])
                await session.flush()
                query=AsyncQuery(Item,session)
                assert await query.count()==1
                assert await query.with_trashed().count()==2
                assert await query.only_trashed().count()==1
                assert (await query.only_trashed().where_key(2).first()).id==2
                assert await query.find(2) is None
        finally:await engine.dispose()
    asyncio.run(run())
