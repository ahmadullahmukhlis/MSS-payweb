import asyncio
from datetime import datetime,timezone
import pytest
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.ext.asyncio import AsyncSession,create_async_engine
from pyweb.database import Model,SoftDeletes
from pyweb.orm_keyset_checkpoint_runner import checkpoint_async_page

class Item(Model,SoftDeletes):
    __tablename__="checkpoint_scoped_async"
    id:Mapped[int]=mapped_column(primary_key=True)

def test_checkpoint_skips_deleted():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as c:await c.run_sync(Item.__table__.create)
            async with AsyncSession(engine) as s,s.begin():
                s.add_all([Item(id=1,deleted_at=datetime.now(timezone.utc)),Item(id=2)])
                await s.flush()
                seen=[]
                result=await checkpoint_async_page(s,Item,lambda s,rows:seen.extend(r.id for r in rows),lambda s:None,lambda *args:True)
                assert seen==[2]
                assert result.processed==1 and result.last_key==2
        finally:await engine.dispose()
    asyncio.run(run())
