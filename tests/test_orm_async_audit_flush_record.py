import asyncio
import pytest
from sqlalchemy.ext.asyncio import AsyncSession,create_async_engine
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from pyweb.orm_model_update_field_snapshot import audit_async_flush_record

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="async_audit_flush"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]

def test_record():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as conn:await conn.run_sync(Base.metadata.create_all)
            async with AsyncSession(engine) as session,session.begin():
                row=Item(id=1,name="before")
                session.add(row)
                await session.flush()
                row.name="after"
                records=[]
                async def record(s,doc):records.append(doc)
                with pytest.raises(PermissionError):
                    await audit_async_flush_record(session,row,["name"],record,actor="owner",authorize=lambda *args:False)
                assert not records
                result=await audit_async_flush_record(session,row,["name"],record,actor="owner",authorize=lambda *args:True)
                assert result["changes"]["name"]["current"]=="after"
                assert records==[result]
        finally:await engine.dispose()
    asyncio.run(run())
