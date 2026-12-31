import asyncio
from sqlalchemy import ForeignKey, select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Model
from pyweb.orm_async_query import AsyncQuery


class BetaFirstParent(Model):
    __tablename__ = "beta_first_n_parent"
    id: Mapped[int] = mapped_column(primary_key=True)


class BetaFirstChild(Model):
    __tablename__ = "beta_first_n_child"
    id: Mapped[int] = mapped_column(primary_key=True)
    parent_id: Mapped[int] = mapped_column(ForeignKey("beta_first_n_parent.id"))


def test_first_n_counts_distinct_joined_models():
    async def exercise():
        engine = create_async_engine("sqlite+aiosqlite://")
        factory = async_sessionmaker(engine, expire_on_commit=False)
        try:
            async with engine.begin() as connection:
                await connection.run_sync(BetaFirstParent.__table__.create)
                await connection.run_sync(BetaFirstChild.__table__.create)
            async with factory.begin() as session:
                session.add_all([BetaFirstParent(id=1), BetaFirstParent(id=2)])
                await session.flush()
                session.add_all([BetaFirstChild(parent_id=i) for i in (1, 1, 1, 2)])
            async with factory.begin() as session:
                statement = select(BetaFirstParent).join(BetaFirstChild).order_by(BetaFirstParent.id)
                query = AsyncQuery(BetaFirstParent, session, statement)
                assert [row.id for row in await query.first_n(2)] == [1, 2]
                assert await AsyncQuery(BetaFirstParent, session, statement.limit(0)).first_n(2) == []
                assert [row.id for row in await AsyncQuery(BetaFirstParent, session, statement.limit(2)).first_n(2)] == [1]
        finally:
            await engine.dispose()
    asyncio.run(exercise())
