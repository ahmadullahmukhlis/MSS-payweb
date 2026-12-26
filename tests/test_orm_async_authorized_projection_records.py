import asyncio
import pytest
from types import SimpleNamespace
from sqlalchemy import select
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from sqlalchemy.ext.asyncio import AsyncSession,create_async_engine
from pyweb.orm_query_projection_records import projection_async_authorized

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="async_projection_records"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]

def test_async_projection():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as conn:await conn.run_sync(Base.metadata.create_all)
            async with AsyncSession(engine) as session,session.begin():
                session.add(Item(id=1,name="a"))
                await session.flush()
                def factory(sync):return SimpleNamespace(model=Item,session=sync,_select=lambda:select(Item))
                async def upper(value):return value.upper()
                contract={"fields":["name"],"transforms":{"name":upper}}
                with pytest.raises(PermissionError):
                    await projection_async_authorized(session,factory,Item,contract,actor="owner",authorize=lambda *args:False)
                assert await projection_async_authorized(session,factory,Item,contract,actor="owner",authorize=lambda *args:True)==({"name":"A"},)
        finally:await engine.dispose()
    asyncio.run(run())
