import asyncio
import pytest
from types import SimpleNamespace
from sqlalchemy import select
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from sqlalchemy.ext.asyncio import AsyncSession,create_async_engine
from pyweb.orm_scoped_distinct_counts_by_field import distinct_counts_async

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="async_distinct_fields"
    id:Mapped[int]=mapped_column(primary_key=True)
    value:Mapped[int|None]

def test_async_counts():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as conn:await conn.run_sync(Base.metadata.create_all)
            async with AsyncSession(engine) as session,session.begin():
                session.add_all([Item(value=v) for v in [1,1,None]])
                await session.flush()
                def factory(sync):return SimpleNamespace(model=Item,session=sync,_select=lambda:select(Item))
                with pytest.raises(PermissionError):await distinct_counts_async(session,factory,Item,["value"],actor="owner",authorize=lambda *args:False)
                assert await distinct_counts_async(session,factory,Item,["value"],actor="owner",authorize=lambda *args:True,include_null=True)=={"value":2}
        finally:await engine.dispose()
    asyncio.run(run())
