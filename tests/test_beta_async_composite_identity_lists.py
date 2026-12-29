import asyncio
import pytest
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Model


class BetaAsyncCompositeListRecord(Model):
    __tablename__ = "beta_async_composite_list_record"
    tenant: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[int] = mapped_column(primary_key=True)


def test_async_composite_identity_lists_and_tuples():
    async def run():
        engine = create_async_engine("sqlite+aiosqlite://")
        factory = async_sessionmaker(engine)
        try:
            async with engine.begin() as conn:
                await conn.run_sync(BetaAsyncCompositeListRecord.__table__.create)
            async with factory.begin() as session:
                session.add_all([BetaAsyncCompositeListRecord(tenant=1, key=2),
                                 BetaAsyncCompositeListRecord(tenant=1, key=3)])
            async with factory() as session:
                query = BetaAsyncCompositeListRecord.async_query(session)
                assert (await query.find([1, 2])).key == 2
                assert (await query.find((1, 3))).key == 3
                assert len(await query.find_many([[1, 2], (1, 3)])) == 2
                assert [row.key for row in await query.where_keys_not([[1, 2]]).all()] == [3]
                for bad in ([1], [1, None], [1, 2, 3]):
                    with pytest.raises(ValueError):
                        query.where_key(bad)
        finally:
            await engine.dispose()
    asyncio.run(run())
