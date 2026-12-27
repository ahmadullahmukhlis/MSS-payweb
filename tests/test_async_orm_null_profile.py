import asyncio
import pytest
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from pyweb.database import Model

class AsyncNullProfileRow(Model):
    __tablename__ = "test_async_null_profile_rows"
    id: Mapped[int] = mapped_column(primary_key=True)
    label: Mapped[str | None] = mapped_column(String(50), nullable=True)
    secret: Mapped[str | None] = mapped_column(String(50), nullable=True)

def test_async_null_profile():
    pytest.importorskip("aiosqlite")
    async def run():
        engine = create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as conn:
                await conn.run_sync(AsyncNullProfileRow.__table__.create)
            async with AsyncSession(engine) as session:
                session.add_all([AsyncNullProfileRow(label=None), AsyncNullProfileRow(label="a")])
                await session.flush()
                query = AsyncNullProfileRow.async_query(session)
                assert await query.null_profile(["label","id"]) == {
                    "label":{"rows":2,"null":1,"non_null":1},
                    "id":{"rows":2,"null":0,"non_null":2}}
                assert (await query.where_equal(label="a").null_profile(["label"]))["label"]["rows"] == 1
                with pytest.raises(ValueError):
                    await query.null_profile(["secret"])
        finally:
            await engine.dispose()
    asyncio.run(run())
