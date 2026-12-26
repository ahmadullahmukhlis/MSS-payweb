import asyncio
import pytest
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.ext.asyncio import AsyncSession,create_async_engine
from pyweb.database import Model
from pyweb.orm_async_query import AsyncQuery
from pyweb.database_query_required_columns import public_projection_async_authorized

class Item(Model):
    __tablename__="async_public_projection"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
    secret:Mapped[str]

def test_async_projection():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as conn:await conn.run_sync(Item.__table__.create)
            async with AsyncSession(engine) as s,s.begin():
                s.add(Item(id=1,name="a",secret="private"))
                await s.flush()
                query=AsyncQuery(Item,s)
                async def authorize(actor,key):return actor=="owner"
                with pytest.raises(ValueError):await public_projection_async_authorized(query,["secret"],actor="owner",authorize=authorize)
                with pytest.raises(PermissionError):await public_projection_async_authorized(query,["name"],actor="guest",authorize=authorize)
                assert await public_projection_async_authorized(query,["name"],required=["id"],actor="owner",authorize=authorize)==[{"id":1,"name":"a"}]
        finally:await engine.dispose()
    asyncio.run(run())
