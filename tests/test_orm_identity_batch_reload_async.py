import asyncio
import pytest
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.ext.asyncio import AsyncSession,create_async_engine
from pyweb.database import Model
from pyweb.orm_model_persistent_identity import identity_reload_many_async
class Item(Model):
    __tablename__="reload_many_async_items"
    id:Mapped[int]=mapped_column(primary_key=True)
def test_batch_identity():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as c:await c.run_sync(Item.__table__.create)
            async with AsyncSession(engine,expire_on_commit=False) as s,s.begin():
                a,b=Item(id=1),Item(id=2)
                s.add_all([a,b])
                await s.flush()
                assert await identity_reload_many_async([a,b],s)==(a,b)
                with pytest.raises(ValueError):await identity_reload_many_async([a,a],s)
                s.expunge(b)
                with pytest.raises(ValueError):await identity_reload_many_async([a,b],s)
                loaded=await identity_reload_many_async([a,b],s,allow_detached=True)
                assert loaded[0] is a and loaded[1].id==2 and loaded[1] is not b
        finally:await engine.dispose()
    asyncio.run(run())
