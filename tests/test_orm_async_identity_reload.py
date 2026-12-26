import asyncio
import pytest
from sqlalchemy.ext.asyncio import AsyncSession,create_async_engine
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from pyweb.orm_model_persistent_identity import identity_reload_async

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="async_identity_reload"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]

def test_identity_reload():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as conn:await conn.run_sync(Base.metadata.create_all)
            async with AsyncSession(engine,expire_on_commit=False) as session:
                row=Item(id=1,name="a")
                session.add(row)
                await session.commit()
                assert await identity_reload_async(row,session) is row
                async with AsyncSession(engine) as other:
                    with pytest.raises(ValueError):await identity_reload_async(row,other)
                    session.expunge(row)
                    with pytest.raises(ValueError):await identity_reload_async(row,other)
                    loaded=await identity_reload_async(row,other,allow_detached=True)
                    assert loaded.id==1 and loaded is not row
        finally:await engine.dispose()
    asyncio.run(run())
