import asyncio
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine,async_sessionmaker
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model
from pyweb.orm_async_query import AsyncQuery


class BetaAsyncMembershipRow(Model):
    __tablename__="beta_async_membership_row"
    id:Mapped[int]=mapped_column(primary_key=True)


def test_async_membership_subqueries():
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as conn:
                await conn.run_sync(BetaAsyncMembershipRow.__table__.create)
            factory=async_sessionmaker(engine)
            async with factory.begin() as session:
                session.add_all([BetaAsyncMembershipRow(id=1),BetaAsyncMembershipRow(id=2)])
                await session.flush()
                query=AsyncQuery(BetaAsyncMembershipRow,session)
                source=select(BetaAsyncMembershipRow.id).where(BetaAsyncMembershipRow.id==2)
                for values in (source,source.scalar_subquery()):
                    assert [row.id for row in await query.where_in("id",values).all()]==[2]
                    assert [row.id for row in await query.where_not_in("id",values).all()]==[1]
                for method in (query.where_in,query.where_not_in):
                    with pytest.raises(ValueError,match="Expected one membership column"):
                        method("id",select(BetaAsyncMembershipRow.id,BetaAsyncMembershipRow.id))
                    with pytest.raises(ValueError,match="Invalid membership values"):
                        method("id",[None])
        finally:await engine.dispose()
    asyncio.run(run())
