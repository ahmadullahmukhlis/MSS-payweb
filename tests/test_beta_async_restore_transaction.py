import asyncio
from datetime import datetime, timezone

from sqlalchemy import String
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Model, SoftDeletes


class BetaRestoreRecord(SoftDeletes, Model):
    __tablename__ = "beta_async_restore_records"
    id: Mapped[int] = mapped_column(primary_key=True)
    group: Mapped[str] = mapped_column(String(30))


def test_bulk_restore_is_scoped_and_rollback_safe():
    async def exercise():
        engine = create_async_engine("sqlite+aiosqlite://")
        factory = async_sessionmaker(engine, expire_on_commit=False)
        try:
            async with engine.begin() as connection:
                await connection.run_sync(BetaRestoreRecord.__table__.create)
            deleted = datetime.now(timezone.utc)
            async with factory.begin() as session:
                session.add_all([
                    BetaRestoreRecord(id=1, group="selected", deleted_at=deleted),
                    BetaRestoreRecord(id=2, group="other", deleted_at=deleted),
                    BetaRestoreRecord(id=3, group="selected"),
                ])
            async with factory() as session:
                transaction = await session.begin()
                query = BetaRestoreRecord.async_query(session).where_equal(group="selected")
                assert await query.bulk_restore() == 1
                assert await query.count() == 2
                await transaction.rollback()
            async with factory.begin() as session:
                query = BetaRestoreRecord.async_query(session).where_equal(group="selected")
                assert await query.count() == 1
                assert await query.bulk_restore() == 1
            async with factory.begin() as session:
                assert await BetaRestoreRecord.async_query(session).count() == 2
                assert await BetaRestoreRecord.async_query(session).count_trashed() == 1
        finally:
            await engine.dispose()
    asyncio.run(exercise())
